namespace OS7.Shell;

/// <summary>
/// Which OS/7 this is, as <c>Get-OS7Version</c> says - for an application's
/// About window (docs/GUI-APPS-PLAN.md G8c).
/// </summary>
/// <remarks>
/// <para>
/// ASKED, NOT READ. The version lives in <c>/usr/lib/os7/release.json</c>, and
/// an application opens no file (G3, held by check-gui-logic.py), so the About
/// window asks the cmdlet every other surface asks - and shows the form that
/// tells two builds apart (<c>Full</c>, IDENTITY-PLAN §5), because the reason
/// anybody opens an About window is to say which one they are running.
/// </para>
/// <para>
/// A FAILURE IS A STATE, NOT AN EXCEPTION. The window says the version could
/// not be read, and why, in the cmdlet's own words - never an empty field.
/// </para>
/// </remarks>
public static class Os7Version
{
	/// <summary>The outcome: either the version, or the reason there is none.</summary>
	public sealed record Answer(string? Version, string? Failure);

	public static async Task<Answer> ReadAsync(PowerShellRunner shell, CancellationToken ct = default)
	{
		const string Script = "Import-Module OS7 -ErrorAction Stop; (Get-OS7Version).Full";

		ShellResult result;
		try
		{
			result = await shell.RunAsync(Script, ct).ConfigureAwait(false);
		}
		catch (Exception ex) when (ex is not OperationCanceledException)
		{
			return new Answer(null, ex.Message);
		}

		if (!result.Ok)
		{
			return new Answer(null, result.Message);
		}

		var version = result.Stdout.Trim();
		return version.Length == 0
			? new Answer(null, "Get-OS7Version returned nothing.")
			: new Answer(version, null);
	}
}
