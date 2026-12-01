using System.Diagnostics;
using System.Text.RegularExpressions;

namespace OS7.Shell;

/// <summary>What running a script produced.</summary>
public sealed record ShellResult(int ExitCode, string Stdout, string Stderr)
{
	public bool Ok => ExitCode == 0;

	/// <summary>
	/// The machine's own words about a failure, cleaned of decoration but not
	/// of meaning.
	/// </summary>
	/// <remarks>
	/// <para>
	/// WHAT IS REMOVED IS EVERYTHING THAT IS NOT THE SENTENCE, and both kinds
	/// were read off a machine on 2026-09-15, in the Versions window, showing a
	/// cmdlet's refusal:
	/// </para>
	/// <list type="bullet">
	///   <item><description>
	///     <c>PowerShellRunner.PlainTextPrefix</c> asks for NormalView, which
	///     puts the message FIRST and whole. What it appends —
	///     <c>At /path/to.ps1:478 char:4</c>, the source excerpt, CategoryInfo,
	///     FullyQualifiedErrorId — is about the module's source and belongs to
	///     nobody reading a window. (ConciseView, the default, is worse: it
	///     wraps the sentence into <c>| </c>-prefixed fragments UNDER a source
	///     excerpt, which is what an operator actually saw.)
	///   </description></item>
	///   <item><description>
	///     <c>OS7-STEP</c> and <c>ZFS-STEP</c> progress lines, which go to
	///     stderr and are not errors. They can even name a step that did not
	///     happen: <c>New-ZfsSnapshot</c> writes its line BEFORE invoking zfs,
	///     so an unprivileged restore prints one for a snapshot it was then
	///     refused (docs/SESSION-VERSIONS-RESTORE-SAFETY.md §2a).
	///   </description></item>
	/// </list>
	/// <para>
	/// THE SENTENCE ITSELF IS NEVER TOUCHED, however many lines it has. A
	/// refusal may legitimately carry the tool's own words on their own lines
	/// (V19's does), so nothing here takes "the first line" — it removes two
	/// recognisable shapes and keeps the rest.
	/// </para>
	/// </remarks>
	public string Message
	{
		get
		{
			var kept = new List<string>();
			foreach (var line in Stderr.Split('\n'))
			{
				var text = line.TrimEnd('\r');
				var trimmed = text.TrimStart();

				if (trimmed.StartsWith("OS7-STEP ", StringComparison.Ordinal)
					|| trimmed.StartsWith("ZFS-STEP ", StringComparison.Ordinal))
				{
					continue;
				}

				// NormalView's trailer starts here and runs to the end.
				if (ErrorTrailer.IsMatch(trimmed))
				{
					break;
				}

				kept.Add(text);
			}

			var message = string.Join(Environment.NewLine, kept).Trim();
			return message.Length > 0
				? message
				: $"pwsh exited {ExitCode} without saying why.";
		}
	}

	/// <summary>
	/// NormalView's <c>At &lt;file&gt;:&lt;line&gt; char:&lt;column&gt;</c>, which
	/// is where the message ends and PowerShell's account of its own source
	/// begins.
	/// </summary>
	private static readonly Regex ErrorTrailer =
		new(@"^At .+:\d+ char:\d+$", RegexOptions.Compiled);
}

/// <summary>
/// The one way an OS/7 application reaches the PowerShell surface.
/// </summary>
/// <remarks>
/// <para>
/// docs/GUI-APPS-PLAN.md G4. It exists as a shared library rather than once per
/// application because it is small and because the two things it gets right are
/// things that were got WRONG first and cost a machine run to find:
/// </para>
/// <list type="bullet">
///   <item><description>
///     <c>$PSStyle.OutputRendering = 'PlainText'</c>. PowerShell colours its
///     error records even with nothing attached to a terminal, and without this
///     the Software Update window drew <c>[31;1m</c> at an operator in the
///     middle of the one sentence explaining what had failed.
///   </description></item>
///   <item><description>
///     The ANSI strip below, as a belt: an application runs whatever
///     <c>pwsh</c> is on PATH, and the pin is not the only possible version.
///   </description></item>
/// </list>
/// <para>
/// A second copy of this in the next application would be a second chance to
/// forget both.
/// </para>
/// <para>
/// POWERSHELL IS NOT HOSTED IN-PROCESS. The `pwsh` on an OS/7 image is the
/// self-contained upstream tarball hook 0020 installs — Microsoft ships no
/// arm64 .deb — not a referenceable library, so Microsoft.PowerShell.SDK would
/// put a SECOND PowerShell inside every application at a version the pin does
/// not name (BUILD-NOTES #93's shape).
/// </para>
/// </remarks>
public sealed class PowerShellRunner
{
	/// <summary>
	/// Prefixed to every script. See the class remarks — this is the real fix,
	/// and <see cref="AnsiEscape"/> is the belt.
	/// </summary>
	/// <remarks>
	/// <c>$ErrorView = 'NormalView'</c> is the third of the same kind, and it
	/// cost a machine run like the other two. PowerShell 7's default is
	/// ConciseView, which renders a thrown exception as a SOURCE EXCERPT with
	/// the message wrapped into <c>| </c>-prefixed fragments beneath it — so the
	/// Versions window drew <c>OperationStopped: …/OS7.BackupRestore.ps1:478</c>
	/// and a row of tildes at an operator, around the one sentence that told
	/// them what to do. NormalView puts the message first and whole;
	/// <see cref="ShellResult.Message"/> drops what it appends.
	/// </remarks>
	public const string PlainTextPrefix =
		"$PSStyle.OutputRendering = 'PlainText'; $ErrorView = 'NormalView'; ";

	/// <summary>ANSI SGR and cursor sequences.</summary>
	private static readonly Regex AnsiEscape =
		new(@"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])", RegexOptions.Compiled);

	private readonly string _pwsh;

	/// <param name="pwshPath">
	/// Named, not searched. `pwsh` is on PATH on every OS/7 machine; the
	/// environment variable exists so a harness can point at another one
	/// without this class growing a search.
	/// </param>
	public PowerShellRunner(string? pwshPath = null)
	{
		_pwsh = pwshPath
			?? Environment.GetEnvironmentVariable("OS7_PWSH")
			?? "pwsh";
	}

	/// <summary>Run one script and hand back what it said.</summary>
	public Task<ShellResult> RunAsync(string script, CancellationToken ct = default) =>
		RunAsync(script, standardInput: null, ct);

	/// <summary>
	/// Run one script with something to read on its standard input.
	/// </summary>
	/// <remarks>
	/// STANDARD INPUT, NOT THE COMMAND LINE, for anything that may hold a
	/// secret. A process's arguments are readable by every account on the
	/// machine through <c>/proc/&lt;pid&gt;/cmdline</c>, and the Containers
	/// window's create dialog carries a container's environment — which is
	/// where passwords are put. <paramref name="standardInput"/> is written and
	/// closed before the output is read.
	/// </remarks>
	public async Task<ShellResult> RunAsync(string script, string? standardInput, CancellationToken ct = default)
	{
		var psi = new ProcessStartInfo
		{
			FileName = _pwsh,
			RedirectStandardOutput = true,
			RedirectStandardError = true,
			RedirectStandardInput = standardInput is not null,
			UseShellExecute = false,
		};

		// As separate arguments, never as one command line. A value reaching a
		// shell is how an argument becomes an injection.
		psi.ArgumentList.Add("-NoProfile");
		psi.ArgumentList.Add("-NonInteractive");
		psi.ArgumentList.Add("-Command");
		psi.ArgumentList.Add(PlainTextPrefix + script);

		return await ProcessRun.RunAsync(psi, standardInput, _pwsh, ct).ConfigureAwait(false);
	}

	/// <summary>
	/// Strip the decoration, keep the message and its line breaks.
	/// </summary>
	public static string Clean(string text) =>
		string.Join(
			Environment.NewLine,
			AnsiEscape.Replace(text, string.Empty)
				.Split('\n')
				.Select(line => line.TrimEnd('\r').Trim())
				.Where(line => line.Length > 0));
}

/// <summary>
/// A line-at-a-time conversation with a process: what
/// <see cref="PolkitSession"/> speaks over. An interface so that a self-test can
/// hold the conversation with no process at all.
/// </summary>
public interface ILineTransport : IAsyncDisposable
{
	/// <summary>Whether the other end has gone away.</summary>
	bool HasExited { get; }

	/// <summary>Its exit code, once it has gone.</summary>
	int ExitCode { get; }

	/// <summary>What it has said on standard error so far.</summary>
	string Stderr { get; }

	/// <summary>Write one line; false when the other end is gone.</summary>
	Task<bool> WriteLineAsync(string line, CancellationToken ct);

	/// <summary>The next line, or null at the end of the stream.</summary>
	Task<string?> ReadLineAsync(CancellationToken ct);

	/// <summary>Wait for the other end to finish, after its output ended.</summary>
	Task WaitForExitAsync(CancellationToken ct);

	/// <summary>
	/// Close standard input. For a process that runs as root this is the ONLY
	/// way to end it: the window cannot signal it.
	/// </summary>
	void CloseInput();
}

/// <summary>A started process as an <see cref="ILineTransport"/>.</summary>
/// <remarks>
/// It lives in this file for the same reason <see cref="ProcessRun"/> does:
/// this is the file check-gui-logic.py lets start a process.
/// </remarks>
internal sealed class ProcessLineTransport : ILineTransport
{
	private readonly Process _process;
	private readonly System.Text.StringBuilder _stderr = new();
	private readonly Task _stderrPump;

	private ProcessLineTransport(Process process)
	{
		_process = process;
		_stderrPump = Task.Run(async () =>
		{
			string? line;
			while ((line = await _process.StandardError.ReadLineAsync().ConfigureAwait(false)) is not null)
			{
				lock (_stderr)
				{
					_stderr.AppendLine(line);
				}
			}
		});
	}

	/// <summary>Start it, or say in a sentence why not.</summary>
	public static (ILineTransport? Transport, string? Failure) Start(ProcessStartInfo psi, string what)
	{
		psi.RedirectStandardInput = true;
		psi.RedirectStandardOutput = true;
		psi.RedirectStandardError = true;
		psi.UseShellExecute = false;
		psi.StandardInputEncoding = new System.Text.UTF8Encoding(false);
		psi.StandardOutputEncoding = new System.Text.UTF8Encoding(false);

		var process = new Process { StartInfo = psi };
		try
		{
			process.Start();
		}
		catch (Exception ex)
		{
			process.Dispose();
			return (null, $"{what} could not be started: {ex.Message}");
		}

		return (new ProcessLineTransport(process), null);
	}

	public bool HasExited => _process.HasExited;

	public int ExitCode => _process.ExitCode;

	public string Stderr
	{
		get
		{
			lock (_stderr)
			{
				return PowerShellRunner.Clean(_stderr.ToString());
			}
		}
	}

	public async Task<bool> WriteLineAsync(string line, CancellationToken ct)
	{
		try
		{
			await _process.StandardInput.WriteLineAsync(line.AsMemory(), ct).ConfigureAwait(false);
			await _process.StandardInput.FlushAsync(ct).ConfigureAwait(false);
			return true;
		}
		catch (Exception ex) when (ex is IOException or ObjectDisposedException or InvalidOperationException)
		{
			return false;
		}
	}

	public Task<string?> ReadLineAsync(CancellationToken ct) =>
		_process.StandardOutput.ReadLineAsync(ct).AsTask();

	public async Task WaitForExitAsync(CancellationToken ct)
	{
		await _process.WaitForExitAsync(ct).ConfigureAwait(false);
		await _stderrPump.ConfigureAwait(false);
	}

	public void CloseInput()
	{
		try
		{
			_process.StandardInput.Close();
		}
		catch (Exception ex) when (ex is IOException or ObjectDisposedException or InvalidOperationException)
		{
			// Already gone, which is what closing it was for.
		}
	}

	public async ValueTask DisposeAsync()
	{
		CloseInput();
		try
		{
			using var wait = new CancellationTokenSource(TimeSpan.FromSeconds(5));
			await _process.WaitForExitAsync(wait.Token).ConfigureAwait(false);
		}
		catch (OperationCanceledException)
		{
			// It ends on its own when it next reads; nothing here can make it.
		}

		_process.Dispose();
	}
}

/// <summary>
/// Starting a process and collecting what it said — ONCE, for both channels.
/// </summary>
/// <remarks>
/// <see cref="PowerShellRunner"/> and <see cref="PolkitHelper"/> both end here,
/// so that reading stdout and stderr concurrently (a child that fills one pipe
/// while the parent waits on the other deadlocks), writing standard input and
/// closing it, and turning a start failure into a sentence are written once.
/// It lives in this file because this is the file check-gui-logic.py lets start
/// a process.
/// </remarks>
internal static class ProcessRun
{
	public static async Task<ShellResult> RunAsync(
		ProcessStartInfo psi, string? standardInput, string what, CancellationToken ct)
	{
		using var process = new Process { StartInfo = psi };

		try
		{
			process.Start();
		}
		catch (Exception ex)
		{
			return new ShellResult(127, string.Empty, $"{what} could not be started: {ex.Message}");
		}

		var stdout = process.StandardOutput.ReadToEndAsync(ct);
		var stderr = process.StandardError.ReadToEndAsync(ct);

		if (standardInput is not null)
		{
			await process.StandardInput.WriteAsync(standardInput.AsMemory(), ct).ConfigureAwait(false);
			process.StandardInput.Close();
		}

		await process.WaitForExitAsync(ct).ConfigureAwait(false);

		return new ShellResult(
			process.ExitCode,
			await stdout.ConfigureAwait(false),
			PowerShellRunner.Clean(await stderr.ConfigureAwait(false)));
	}
}
