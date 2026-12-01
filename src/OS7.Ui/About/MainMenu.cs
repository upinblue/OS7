using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Layout;
using Avalonia.Media;

namespace OS7.Ui.About;

/// <summary>
/// An OS/7 application's main menu: the button and the menu behind it
/// (docs/GUI-APPS-PLAN.md G8c).
/// </summary>
/// <remarks>
/// <para>
/// GNOME'S PRIMARY MENU, because GNOME is the platform here (HIG, Menus, read
/// 2026-12-01): the "open menu" icon - three bars - labelled "Main Menu", F10
/// opens it, and "About &lt;App&gt;" is its last item. These windows have a
/// title bar Mutter draws (G8a) and no header bar, so the button sits at the
/// trailing end of the window's first row instead of in a header bar.
/// </para>
/// <para>
/// One item today. It is a menu and not an "About" button because that is
/// where an operator who knows GNOME looks, and because the next item - Help,
/// Keyboard Shortcuts - goes in the same place without moving this one.
/// </para>
/// </remarks>
public static class MainMenu
{
	// The three bars of GNOME's open-menu-symbolic, on a 16-unit grid: an
	// icon, not a mark, so it is drawn here rather than taken from brand/.
	private const string OpenMenuIcon = "M2 3h12v1.5H2z M2 7.25h12v1.5H2z M2 11.5h12v1.5H2z";

	public static Button Create(Window owner, AboutFacts facts,
		Func<CancellationToken, Task<AboutVersion>> readVersion)
	{
		var about = new MenuItem { Header = $"About {facts.AppName}" };
		about.Click += async (_, _) =>
			await new AboutWindow(facts, readVersion).ShowDialog(owner);

		var icon = new PathIcon { Data = StreamGeometry.Parse(OpenMenuIcon) };
		icon.Bind(Layoutable.WidthProperty, owner.GetResourceObservable("leo_size_icon"));
		icon.Bind(Layoutable.HeightProperty, owner.GetResourceObservable("leo_size_icon"));

		var button = new Button
		{
			Content = icon,
			Flyout = new MenuFlyout { Items = { about }, Placement = PlacementMode.BottomEdgeAlignedRight },
			VerticalAlignment = VerticalAlignment.Top,
			HorizontalAlignment = HorizontalAlignment.Right,
		};
		AutomationProperties.SetName(button, "Main Menu");
		ToolTip.SetTip(button, "Main Menu (F10)");

		owner.KeyBindings.Add(new KeyBinding
		{
			Gesture = new KeyGesture(Key.F10),
			Command = new AboutWindow.Act(() => button.Flyout?.ShowAt(button)),
		});
		return button;
	}
}
