<#
.SYNOPSIS
	What /usr/libexec/os7-container-helper{,-destroy} run, as root, under
	pkexec. Internal.

.DESCRIPTION
	docs/CONTAINERS-PLAN.md CT5. The Containers window never runs as root; when
	the operator is not one of the accounts that hold the engine's socket, it
	signs in through polkit and sends each verb here.

	THIS FILE DECIDES NOTHING. Which verbs exist, which class each is, and what
	each one does are Invoke-OS7ContainerVerb's table, in the OS7 module — the
	same table the window reaches directly when it does not need this. What is
	here is the trust boundary, and only that:

	  * the CHANNEL comes from the wrapper pkexec started, never from the
	    caller: `operate` runs Read and Operate verbs, `destroy` runs Destroy
	    verbs, `install` runs the one Install verb, and Invoke-OS7ContainerVerb
	    refuses the rest by name;
	  * every argument is refused if it carries a control character — a
	    container name never does, and a line break is how an argument would
	    turn into something else further down. `\z`, not `$`: in .NET `$`
	    matches before a trailing newline (BUILD-NOTES #151);
	  * the answer is JSON on stdout and a refusal is ONE sentence on stderr
	    with a non-zero exit, which is what OS7.Shell reads.

	A verb that takes a description reads it on standard input, which pkexec
	passes through. It is never a command-line argument, because a command line
	is readable by every account on the machine and a container's environment
	holds passwords.

	THE SESSION (`os7-container-helper session [idle-seconds]`). One pkexec
	per verb meant one polkit question per verb whenever polkit had nothing
	remembered — and it remembers for five minutes FROM SIGN-IN, not from last
	use (M-CT22), and not at all in a remote session, where `allow_any` is
	auth_admin: over RDP one click on Start was three password dialogs (the
	verb, then `host` and `list` to redraw). So the window asks ONCE and keeps
	this process, and sends it one request per line on standard input:

	    {"id":1,"verb":"list","args":[],"input":null}

	and gets one answer per line on standard output:

	    {"os7session":1,"id":1,"exit":0,"stdout":"[...]","stderr":""}

	The first line it writes is {"os7session":1,"ready":true,...}, which is how
	the window knows polkit said yes — pkexec only starts this file then.

	WHAT DOES NOT CHANGE: the channel is still the wrapper's, and a session
	exists only on `operate`. Installing is a separate helper that polkit asks
	every time, and the Install verb sent here is refused by
	Invoke-OS7ContainerVerb's -Class.

	REMOVING RUNS HERE TOO (the owner's decision, 2026-12-01): inside a signed-in
	window the window's own question - which says what is lost, a volume's
	data included - is the confirmation, and polkit is not asked a second
	time. os7-container-helper-destroy and its action stay for a caller that
	wants one verb with its own prompt. Every argument passes
	the same control-character rule. A verb that reads a description gets it
	from the request's `input` field, and a request without one is REFUSED
	rather than allowed to fall through to Invoke-OS7ContainerVerb's
	[Console]::In.ReadToEnd() — which would read the session's own request
	stream and hang it.

	WHEN IT ENDS: when standard input closes — the window closed or died, and
	since the kernel closes a dead process's pipes nothing is left behind a
	crashed window — or after idle-seconds (at most and by default 900) with no
	request. The window cannot kill this process, which is root's; closing
	the pipe is the only way, and it is enough.
#>
[CmdletBinding()]
param(
	[Parameter(Mandatory)][ValidateSet('operate', 'destroy', 'install')][string]$Channel,
	[Parameter(Mandatory)][ValidatePattern('^[a-z][a-z-]{0,31}\z')][string]$Verb,
	[Parameter(ValueFromRemainingArguments)][string[]]$Argument = @()
)

$ErrorActionPreference = 'Stop'
$PSStyle.OutputRendering = 'PlainText'
$ErrorView = 'NormalView'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

foreach ($a in $Argument) {
	if ($a -notmatch '^[^\x00-\x1f\x7f]{0,256}\z') {
		[Console]::Error.WriteLine("os7-container-helper: an argument to '$Verb' carries a control character or is too long, so nothing was run.")
		exit 2
	}
}

if ($Verb -eq 'session') {
	if ($Channel -ne 'operate') {
		[Console]::Error.WriteLine("os7-container-helper: only the operate helper holds a session. Removing and installing ask polkit every time, so '$Channel' runs one verb per call.")
		exit 2
	}

	$idleSeconds = 900
	if ($Argument.Count -gt 1 -or ($Argument.Count -eq 1 -and ($Argument[0] -notmatch '^[0-9]{1,3}\z' -or [int]$Argument[0] -lt 1 -or [int]$Argument[0] -gt 900))) {
		[Console]::Error.WriteLine('os7-container-helper: a session takes one argument, the idle time in seconds (1 to 900), so nothing was run.')
		exit 2
	}
	if ($Argument.Count -eq 1) { $idleSeconds = [int]$Argument[0] }

	try {
		Import-Module OS7 -ErrorAction Stop
		$readsInput = @{}
		foreach ($known in Get-OS7ContainerVerb) { $readsInput[$known.Verb] = [bool]$known.Input }
	}
	catch {
		[Console]::Error.WriteLine($_.Exception.Message)
		exit 1
	}

	# A StreamReader over the raw stream, NOT [Console]::In: that is a
	# synchronised reader whose ReadLineAsync blocks the caller, so the idle
	# timeout below would never fire.
	$requests = [System.IO.StreamReader]::new([Console]::OpenStandardInput(), [System.Text.UTF8Encoding]::new($false))

	function Send-SessionLine([hashtable]$Line) {
		$Line['os7session'] = 1
		[Console]::Out.WriteLine(($Line | ConvertTo-Json -Compress -Depth 3))
		[Console]::Out.Flush()
	}

	Send-SessionLine @{ ready = $true; idleSeconds = $idleSeconds; pid = $PID }

	while ($true) {
		$pending = $requests.ReadLineAsync()
		if (-not $pending.Wait([TimeSpan]::FromSeconds($idleSeconds))) {
			[Console]::Error.WriteLine("os7-container-helper: the sign-in ended after $idleSeconds seconds without a request.")
			exit 0
		}
		$line = $pending.Result
		if ($null -eq $line) { exit 0 }
		if ($line.Trim().Length -eq 0) { continue }

		$reply = @{ id = $null; exit = 0; stdout = ''; stderr = '' }
		try {
			$request = $null
			try { $request = $line | ConvertFrom-Json -AsHashtable -Depth 4 }
			catch { throw [System.ArgumentException]::new('A request was not one JSON object on one line, so nothing was run.') }
			if ($request -isnot [System.Collections.IDictionary]) {
				throw [System.ArgumentException]::new('A request was not one JSON object on one line, so nothing was run.')
			}
			$reply.id = $request['id']

			$requestVerb = $request['verb']
			# -cnotmatch: PowerShell's -notmatch ignores case, and so does the
			# verb table's dictionary, so 'Remove' would reach the table as
			# 'remove'. The class wall would still stop it; this keeps the
			# name rule the rule it says it is.
			if ($requestVerb -isnot [string] -or $requestVerb -cnotmatch '^[a-z][a-z-]{0,31}\z' -or $requestVerb -eq 'session') {
				throw [System.ArgumentException]::new('A request named no verb this helper could run, so nothing was run.')
			}

			$requestArguments = @()
			foreach ($a in @($request['args'])) {
				if ($null -eq $a) { continue }
				if ($a -isnot [string] -or $a -notmatch '^[^\x00-\x1f\x7f]{0,256}\z') {
					throw [System.ArgumentException]::new("An argument to '$requestVerb' is not a string, carries a control character or is too long, so nothing was run.")
				}
				$requestArguments += $a
			}
			if ($requestArguments.Count -gt 16) {
				throw [System.ArgumentException]::new("'$requestVerb' was sent more than 16 arguments, so nothing was run.")
			}

			$requestInput = $request['input']
			if ($null -ne $requestInput -and $requestInput -isnot [string]) {
				throw [System.ArgumentException]::new("The description sent with '$requestVerb' is not a string, so nothing was run.")
			}
			if ($readsInput[$requestVerb] -and [string]::IsNullOrWhiteSpace($requestInput)) {
				throw [System.ArgumentException]::new("'$requestVerb' reads a description, and the request carried none, so nothing was run.")
			}
			if (-not $readsInput[$requestVerb]) { $requestInput = $null }
		}
		catch {
			$reply.exit = 2
			$reply.stderr = $_.Exception.Message
			Send-SessionLine $reply
			continue
		}

		try {
			$verbErrors = $null
			$reply.stdout = [string](Invoke-OS7ContainerVerb -Verb $requestVerb -Argument $requestArguments -InputJson $requestInput `
					-Class 'Read', 'Operate', 'Destroy' -ErrorVariable verbErrors 2>$null)
			if ($verbErrors) { $reply.stderr = (@($verbErrors) | ForEach-Object { "$_" }) -join "`n" }
		}
		catch {
			$reply.exit = 1
			$reply.stdout = ''
			$reply.stderr = $_.Exception.Message
		}
		Send-SessionLine $reply
	}
}

$classes = switch ($Channel) {
	'destroy' { @('Destroy') }
	'install' { @('Install') }
	default { @('Read', 'Operate') }
}

try {
	Import-Module OS7 -ErrorAction Stop
	Invoke-OS7ContainerVerb -Verb $Verb -Argument $Argument -Class $classes
}
catch {
	[Console]::Error.WriteLine($_.Exception.Message)
	exit 1
}
