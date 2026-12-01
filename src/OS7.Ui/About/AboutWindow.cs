using Avalonia;
using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Controls.Shapes;
using Path = Avalonia.Controls.Shapes.Path;
using Avalonia.Input;
using Avalonia.Input.Platform;
using Avalonia.Layout;
using Avalonia.Media;

using static OS7.Ui.LeonardoTokens;

namespace OS7.Ui.About;

/// <summary>What an About window says about the application it belongs to.</summary>
/// <param name="AppName">The application's name, as its menu entry and title bar say it.</param>
/// <param name="Description">One sentence: what the application is for.</param>
public sealed record AboutFacts(string AppName, string Description);

/// <summary>The machine's answer to "which OS/7 is this": a version, or why there is none.</summary>
public sealed record AboutVersion(string? Version, string? Failure);

/// <summary>
/// An OS/7 application's About window (docs/GUI-APPS-PLAN.md G8c).
/// </summary>
/// <remarks>
/// <para>
/// THE PLATFORM DECIDES ITS SHAPE. Leonardo has no Linux dialect, so GNOME's
/// guidance is the platform here (read 2026-12-01): an About window is a
/// secondary window, modal to its parent, no bigger than it, closed by Esc and
/// Ctrl+W, and it is reached from the main menu as "About &lt;App&gt;" (HIG,
/// Windows; HIG, Menus). Its order is libadwaita's AdwAboutDialog's: name,
/// what it is, version, who made it, the website, the licence.
/// </para>
/// <para>
/// LEONARDO DECIDES ITS CONTENT. The page margin is space.l; the name is the
/// view role and the rest body, secondary and meta; there is no accent
/// surface, because nothing here is an action that deserves one. up in blue's
/// wordmark is Leonardo's own file (Brand/UpInBlue.axaml, generated) on one of
/// the combinations Leonardo allows - brand on sky in light, white on depth
/// in dark - at 160 px, above the 120 px below which the short form is due.
/// </para>
/// <para>
/// BUILT IN CODE, like the other dialogs in this family: a hand-written
/// InitializeComponent beside a generated one is BUILD-NOTES #152.
/// </para>
/// </remarks>
public sealed class AboutWindow : Window
{
	public const string Website = "https://github.com/upinblue/os7";
	public const string WebsiteText = "github.com/upinblue/os7";
	public const string Legal = "MIT License · Copyright (c) 2026 up in blue GmbH";
	public const double WordmarkWidth = 160;

	private readonly AboutFacts _facts;
	private readonly TextBlock _version = new() { TextWrapping = TextWrapping.Wrap };
	private readonly TextBlock _versionReason = new() { TextWrapping = TextWrapping.Wrap, IsVisible = false };
	private readonly TextBlock _copied = new() { IsVisible = false };
	private AboutVersion? _answer;

	public AboutWindow(AboutFacts facts, Func<CancellationToken, Task<AboutVersion>> readVersion)
	{
		_facts = facts;
		Title = $"About {facts.AppName}";
		Width = 420;
		SizeToContent = SizeToContent.Height;
		CanResize = false;
		// A modal window is not minimised on its own: its parent waits for it
		// (HIG, Windows: secondary windows are modal to their primary).
		CanMinimize = false;
		CanMaximize = false;
		ShowInTaskbar = false;
		WindowStartupLocation = WindowStartupLocation.CenterOwner;

		_version.Classes.Add("secondary");
		_version.Text = "Reading the OS/7 version…";
		_versionReason.Classes.Add("secondary");
		_copied.Classes.Add("meta");
		AutomationProperties.SetLiveSetting(_copied, AutomationLiveSetting.Polite);

		var name = new TextBlock { Text = facts.AppName, TextWrapping = TextWrapping.Wrap };
		name.Classes.Add("view");
		var description = new TextBlock { Text = facts.Description, TextWrapping = TextWrapping.Wrap };
		description.Classes.Add("secondary");

		var link = new HyperlinkButton
		{
			Content = WebsiteText,
			NavigateUri = new Uri(Website),
			Padding = new Thickness(0),
		};
		ToolTip.SetTip(link, Website);

		var legal = new TextBlock { Text = Legal, TextWrapping = TextWrapping.Wrap };
		legal.Classes.Add("meta");

		var copy = new Button { Content = "Copy Details" };
		ToolTip.SetTip(copy, "Copies the application's name and the OS/7 version, for a support request");
		copy.Click += async (_, _) => await CopyDetailsAsync();

		var close = new Button { Content = "Close", IsDefault = true, IsCancel = true };
		close.Click += (_, _) => Close();

		var buttons = new StackPanel
		{
			Orientation = Orientation.Horizontal,
			HorizontalAlignment = HorizontalAlignment.Right,
			Spacing = Space.S,
			Children = { copy, close },
		};

		Content = new StackPanel
		{
			// Leonardo: the page margin is space.l; within a group space.xs to
			// space.s, between groups space.m, and the buttons stand apart.
			Margin = new Thickness(Space.L),
			Children =
			{
				name,
				Spaced(description, Space.Xs),
				Spaced(_version, Space.M),
				Spaced(_versionReason, Space.Xs),
				Spaced(Wordmark(), Space.L),
				Spaced(link, Space.M),
				Spaced(legal, Space.Xs),
				Spaced(buttons, Space.L),
				Spaced(_copied, Space.S),
			},
		};

		// Ctrl+W closes, as every GNOME window does; Esc is Close's IsCancel.
		KeyBindings.Add(new KeyBinding
		{
			Gesture = new KeyGesture(Key.W, KeyModifiers.Control),
			Command = new Act(Close),
		});

		Opened += async (_, _) => Show(await readVersion(CancellationToken.None));
	}

	/// <summary>The text Copy Details puts on the clipboard. Public so self-tests can hold it.</summary>
	public static string Details(AboutFacts facts, AboutVersion? answer) =>
		answer?.Version is { } v
			? $"{facts.AppName}\nOS/7 {v}\n"
			: $"{facts.AppName}\nOS/7 version unknown: {answer?.Failure ?? "not read yet"}\n";

	private void Show(AboutVersion answer)
	{
		_answer = answer;
		if (answer.Version is { } v)
		{
			_version.Text = $"OS/7 {v}";
			_version.Classes.Remove("secondary");
			_versionReason.IsVisible = false;
		}
		else
		{
			_version.Text = "The OS/7 version could not be read.";
			_version.Classes.Remove("secondary");
			_versionReason.Text = answer.Failure;
			_versionReason.IsVisible = !string.IsNullOrWhiteSpace(answer.Failure);
		}
	}

	private async Task CopyDetailsAsync()
	{
		var clipboard = GetTopLevel(this)?.Clipboard;
		if (clipboard is null)
		{
			_copied.Text = "There is no clipboard to copy to.";
			_copied.IsVisible = true;
			return;
		}

		await clipboard.SetTextAsync(Details(_facts, _answer));
		_copied.Text = "Copied to the clipboard.";
		_copied.IsVisible = true;
	}

	/// <summary>
	/// up in blue's wordmark on its plate. The plate is the window ground in
	/// light (sky - invisible, and the reason it is allowed) and depth in dark.
	/// </summary>
	private Control Wordmark()
	{
		var path = new Path { Stretch = Stretch.Uniform };
		path.Bind(Path.DataProperty, this.GetResourceObservable("uib_wordmark"));
		path.Bind(Shape.FillProperty, this.GetResourceObservable("leo_wordmark_brush"));

		var plate = new Border
		{
			Child = new Viewbox { Width = WordmarkWidth, Child = path },
			// space.m around the mark: more than Leonardo's clear space (twice
			// the stroke, about 6 % of the logo's width - 9.6 at 160).
			Padding = new Thickness(Space.M),
			HorizontalAlignment = HorizontalAlignment.Left,
		};
		plate.Bind(Border.BackgroundProperty, this.GetResourceObservable("leo_wordmark_plate_brush"));
		plate.Bind(Border.CornerRadiusProperty, this.GetResourceObservable("leo_radius_m"));
		AutomationProperties.SetName(plate, "up in blue");
		ToolTip.SetTip(plate, "Made by up in blue");

		// The plate's inset is drawn into the margin, so the wordmark's left
		// edge - not the plate's - stands on the page's alignment line.
		plate.Margin = new Thickness(-Space.M, 0, 0, 0);
		return plate;
	}

	private static Control Spaced(Control control, double above)
	{
		control.Margin = new Thickness(control.Margin.Left, above, control.Margin.Right, control.Margin.Bottom);
		return control;
	}

	/// <summary>The smallest ICommand there is, for a key binding.</summary>
	internal sealed class Act(Action run) : System.Windows.Input.ICommand
	{
		public event EventHandler? CanExecuteChanged { add { } remove { } }
		public bool CanExecute(object? parameter) => true;
		public void Execute(object? parameter) => run();
	}
}
