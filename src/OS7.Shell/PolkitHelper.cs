using System.Diagnostics;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace OS7.Shell;

/// <summary>
/// The one way an OS/7 application reaches something as root: an OS/7 helper,
/// started through <c>pkexec</c>, behind a polkit action.
/// </summary>
/// <remarks>
/// <para>
/// docs/GUI-APPS-PLAN.md G5 and docs/CONTAINERS-PLAN.md CT5. An application
/// never runs as root and never asks for a password itself: pkexec asks polkit,
/// polkit asks the operator in its OWN dialog, and the application only learns
/// the answer. <c>pkexec pwsh</c> — a whole shell as root — is what G5 refuses;
/// this starts a named helper whose verbs are a fixed table, and nothing else.
/// </para>
/// <para>
/// THE PROGRAM IS NOT THE CALLER'S TO CHOOSE. A caller names a helper
/// (<c>os7-container-helper</c>); this class puts <c>/usr/libexec/</c> in front
/// of it and refuses any name that is not <c>os7-</c> and lower-case letters,
/// digits and dashes. polkit's action is keyed on that exact path
/// (<c>org.freedesktop.policykit.exec.path</c>), so a path assembled from
/// anything else would either be refused by polkit or, worse, match an action
/// meant for something else. installer/testing/check-gui-logic.py holds that
/// this is the only file under src/ allowed to name pkexec.
/// </para>
/// <para>
/// pkexec's own exit codes are part of its contract and are read here, once:
/// 126 when the operator dismissed the dialog, 127 when the authorisation was
/// refused or the helper could not be run. Anything else is the helper's.
/// </para>
/// </remarks>
public sealed class PolkitHelper
{
	/// <summary>Where every OS/7 helper lives.</summary>
	public const string HelperDirectory = "/usr/libexec/";

	/// <summary>pkexec: the operator closed the authentication dialog.</summary>
	public const int Dismissed = 126;

	/// <summary>pkexec: not authorised, or the helper could not be run.</summary>
	public const int NotAuthorized = 127;

	private static readonly Regex HelperName = new(@"^os7-[a-z0-9-]+$", RegexOptions.Compiled);

	private readonly string _pkexec;

	/// <param name="pkexecPath">
	/// Named, not searched; <c>OS7_PKEXEC</c> lets a harness point elsewhere
	/// without this class growing a search.
	/// </param>
	public PolkitHelper(string? pkexecPath = null)
	{
		_pkexec = pkexecPath
			?? Environment.GetEnvironmentVariable("OS7_PKEXEC")
			?? "pkexec";
	}

	/// <summary>The absolute path a helper name stands for, or an exception.</summary>
	public static string PathFor(string helper)
	{
		if (!HelperName.IsMatch(helper))
		{
			throw new ArgumentException(
				$"'{helper}' is not an OS/7 helper name (os7-, then lower-case letters, digits and dashes).",
				nameof(helper));
		}

		return HelperDirectory + helper;
	}

	/// <summary>Whether a result is the operator having said no in polkit's dialog.</summary>
	public static bool WasDismissed(ShellResult result) => result.ExitCode == Dismissed;

	/// <summary>Run one helper verb as root, with polkit's consent.</summary>
	public async Task<ShellResult> RunAsync(
		string helper,
		IReadOnlyList<string> arguments,
		string? standardInput,
		CancellationToken ct = default)
	{
		var psi = new ProcessStartInfo
		{
			FileName = _pkexec,
			RedirectStandardOutput = true,
			RedirectStandardError = true,
			RedirectStandardInput = standardInput is not null,
			UseShellExecute = false,
		};

		// As separate arguments, never as one command line — and pkexec takes
		// the program's arguments verbatim after its path.
		psi.ArgumentList.Add(PathFor(helper));
		foreach (var argument in arguments)
		{
			psi.ArgumentList.Add(argument);
		}

		var result = await ProcessRun.RunAsync(psi, standardInput, _pkexec, ct).ConfigureAwait(false);
		return Explain(result);
	}

	/// <summary>
	/// Start a helper that stays, behind ONE polkit question: the
	/// <see cref="PolkitSession"/> the caller then sends verbs down.
	/// </summary>
	/// <remarks>
	/// pkexec asks polkit before it starts the helper, so the session's first
	/// line — the helper saying it is ready — is the proof that polkit said
	/// yes. A dismissed dialog never starts it: the output ends, and pkexec's
	/// own exit code says why, exactly as for <see cref="RunAsync"/>.
	/// </remarks>
	public async Task<(PolkitSession? Session, ShellResult? Failure)> StartSessionAsync(
		string helper,
		IReadOnlyList<string> arguments,
		CancellationToken ct = default)
	{
		var psi = new ProcessStartInfo { FileName = _pkexec };
		psi.ArgumentList.Add(PathFor(helper));
		foreach (var argument in arguments)
		{
			psi.ArgumentList.Add(argument);
		}

		var (transport, failure) = ProcessLineTransport.Start(psi, _pkexec);
		if (transport is null)
		{
			return (null, new ShellResult(NotAuthorized, string.Empty, failure!));
		}

		return await PolkitSession.OpenAsync(transport, ct).ConfigureAwait(false);
	}

	/// <summary>pkexec's two refusals in a sentence, when it left none.</summary>
	public static ShellResult Explain(ShellResult result)
	{
		if (result.ExitCode is Dismissed or NotAuthorized && string.IsNullOrWhiteSpace(result.Stderr))
		{
			return result with
			{
				Stderr = result.ExitCode == Dismissed
					? "The authentication dialog was closed, so nothing was done."
					: "polkit did not authorise this, or the helper is not installed.",
			};
		}

		return result;
	}
}

/// <summary>
/// One root helper, authorised once, answering one verb per line for as long as
/// the application keeps it.
/// </summary>
/// <remarks>
/// <para>
/// docs/CONTAINERS-PLAN.md CT5, as amended 2026-11-13. One pkexec per verb made
/// polkit ask once per verb whenever it had nothing remembered — and it
/// remembers for five minutes FROM SIGN-IN (M-CT22) and never in a remote
/// session, so over RDP one click on Start was three dialogs. A session asks
/// once. The helper on the other end is still the one with the fixed verb
/// table and the class wall; only its lifetime changed.
/// </para>
/// <para>
/// THE WIRE. A request is one JSON object on one line —
/// <c>{"id":1,"verb":"list","args":[],"input":null}</c> — and an answer is one
/// line marked <c>"os7session":1</c> carrying the same id, the helper's exit
/// code, the verb's stdout and its stderr. A line on stdout that is not marked
/// is skipped rather than read as an answer (BUILD-NOTES #60: a stream that
/// reaches stdout must not become the JSON). Requests are sent one at a time;
/// the gate below is what makes the id check a check and not a hope.
/// </para>
/// <para>
/// HOW IT ENDS. The application cannot signal a process that runs as root, so
/// the session ends when its standard input closes — <see cref="DisposeAsync"/>,
/// or the application dying, whose pipes the kernel closes — or when the helper
/// has had no request for its idle time and leaves by itself. A session that
/// has ended answers <see cref="Ended"/>; the caller decides whether to ask
/// polkit again.
/// </para>
/// </remarks>
public sealed class PolkitSession : IAsyncDisposable
{
	/// <summary>
	/// The session had ended — this class's code, not pkexec's (which uses 126
	/// and 127) and not the helper's (0, 1, 2).
	/// </summary>
	public const int Ended = 125;

	private readonly ILineTransport _transport;
	private readonly SemaphoreSlim _gate = new(1, 1);
	private long _next;
	private bool _ended;

	private PolkitSession(ILineTransport transport, int idleSeconds)
	{
		_transport = transport;
		IdleSeconds = idleSeconds;
	}

	/// <summary>How long the helper waits for a request before it leaves.</summary>
	public int IdleSeconds { get; }

	/// <summary>Whether a verb sent now would reach the helper.</summary>
	public bool IsAlive => !_ended && !_transport.HasExited;

	/// <summary>Whether a result is a session that had ended.</summary>
	public static bool WasEnded(ShellResult result) => result.ExitCode == Ended;

	/// <summary>
	/// Wait for the helper's ready line over a transport that is already
	/// started. Public so that a self-test can hold the conversation over a
	/// transport with no process behind it.
	/// </summary>
	public static async Task<(PolkitSession? Session, ShellResult? Failure)> OpenAsync(
		ILineTransport transport, CancellationToken ct = default)
	{
		while (true)
		{
			var line = await transport.ReadLineAsync(ct).ConfigureAwait(false);
			if (line is null)
			{
				await transport.WaitForExitAsync(ct).ConfigureAwait(false);
				var failure = PolkitHelper.Explain(new ShellResult(transport.ExitCode, string.Empty, transport.Stderr));
				await transport.DisposeAsync().ConfigureAwait(false);
				return (null, failure.Ok
					? failure with { ExitCode = Ended, Stderr = "The helper ended before it said it was ready." }
					: failure);
			}

			if (Marked(line) is not { } root)
			{
				continue;
			}

			using (root)
			{
				if (root.RootElement.TryGetProperty("ready", out var ready) && ready.ValueKind == JsonValueKind.True)
				{
					var idle = root.RootElement.TryGetProperty("idleSeconds", out var s) && s.TryGetInt32(out var n) ? n : 0;
					return (new PolkitSession(transport, idle), null);
				}
			}
		}
	}

	/// <summary>One request, as the line the helper reads.</summary>
	public static string RequestLine(long id, string verb, IReadOnlyList<string> arguments, string? input)
	{
		using var buffer = new MemoryStream();
		using (var w = new Utf8JsonWriter(buffer))
		{
			w.WriteStartObject();
			w.WriteNumber("id", id);
			w.WriteString("verb", verb);
			w.WriteStartArray("args");
			foreach (var argument in arguments)
			{
				w.WriteStringValue(argument);
			}

			w.WriteEndArray();
			if (input is null)
			{
				w.WriteNull("input");
			}
			else
			{
				w.WriteString("input", input);
			}

			w.WriteEndObject();
		}

		return System.Text.Encoding.UTF8.GetString(buffer.ToArray());
	}

	/// <summary>
	/// The answer to request <paramref name="id"/>, or null when the line is
	/// not one — unmarked output, the ready line, or another request's id.
	/// </summary>
	public static ShellResult? ReadAnswer(string line, long id)
	{
		if (Marked(line) is not { } doc)
		{
			return null;
		}

		using (doc)
		{
			var root = doc.RootElement;
			if (!root.TryGetProperty("id", out var answered) || !answered.TryGetInt64(out var n) || n != id
				|| !root.TryGetProperty("exit", out var exit) || !exit.TryGetInt32(out var code))
			{
				return null;
			}

			var stdout = root.TryGetProperty("stdout", out var o) && o.ValueKind == JsonValueKind.String ? o.GetString()! : string.Empty;
			var stderr = root.TryGetProperty("stderr", out var e) && e.ValueKind == JsonValueKind.String ? e.GetString()! : string.Empty;
			return new ShellResult(code, stdout, PowerShellRunner.Clean(stderr));
		}
	}

	/// <summary>Run one verb through the session.</summary>
	public async Task<ShellResult> RunAsync(
		string verb, IReadOnlyList<string> arguments, string? input, CancellationToken ct = default)
	{
		await _gate.WaitAsync(ct).ConfigureAwait(false);
		try
		{
			if (!IsAlive)
			{
				return EndedBefore();
			}

			var id = ++_next;
			if (!await _transport.WriteLineAsync(RequestLine(id, verb, arguments, input), ct).ConfigureAwait(false))
			{
				_ended = true;
				return EndedBefore();
			}

			while (true)
			{
				string? line;
				try
				{
					line = await _transport.ReadLineAsync(ct).ConfigureAwait(false);
				}
				catch (OperationCanceledException)
				{
					// The stream is now mid-answer; nothing after this could be
					// trusted to belong to the next request.
					_ended = true;
					throw;
				}

				if (line is null)
				{
					_ended = true;
					return new ShellResult(Ended, string.Empty,
						$"The sign-in ended while '{verb}' was running, so whether it was done is not known. "
						+ "Refresh shows what the engine holds now." + HelperSaid());
				}

				if (ReadAnswer(line, id) is { } answer)
				{
					return answer;
				}
			}
		}
		finally
		{
			_gate.Release();
		}
	}

	/// <summary>
	/// Close the helper's standard input, which is how it ends.
	/// </summary>
	public async ValueTask DisposeAsync()
	{
		_ended = true;
		await _transport.DisposeAsync().ConfigureAwait(false);
		_gate.Dispose();
	}

	private ShellResult EndedBefore() =>
		new(Ended, string.Empty, "The sign-in had ended, so nothing was sent." + HelperSaid());

	private string HelperSaid()
	{
		var said = _transport.Stderr.Trim();
		return said.Length > 0 ? $" ({said})" : string.Empty;
	}

	private static JsonDocument? Marked(string line)
	{
		var text = line.Trim();
		if (!text.StartsWith('{') || !text.Contains("\"os7session\"", StringComparison.Ordinal))
		{
			return null;
		}

		try
		{
			var doc = JsonDocument.Parse(text);
			if (doc.RootElement.ValueKind == JsonValueKind.Object
				&& doc.RootElement.TryGetProperty("os7session", out var mark)
				&& mark.ValueKind == JsonValueKind.Number)
			{
				return doc;
			}

			doc.Dispose();
		}
		catch (JsonException)
		{
			// Not an answer, whatever it looked like.
		}

		return null;
	}
}
