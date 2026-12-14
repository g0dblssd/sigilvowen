using Godot;

namespace Sigilwoven;

/// <summary>Pause menu, and the single owner of Escape and the window hotkeys.</summary>
public partial class PauseMenuUI : CanvasLayer
{
    public static PauseMenuUI? Instance { get; private set; }
    private Control _screen = null!;

    public PauseMenuUI()
    {
        Layer = 110;
        ProcessMode = ProcessModeEnum.Always;
    }

    public override void _Ready()
    {
        Instance = this;
        _screen = new Control { AnchorRight = 1f, AnchorBottom = 1f, Visible = false, MouseFilter = Control.MouseFilterEnum.Stop };
        UiTheme.Apply(_screen);
        AddChild(_screen);
        _screen.AddChild(new ColorRect { AnchorRight = 1f, AnchorBottom = 1f, Color = new Color(0.01f, 0.006f, 0.008f, 0.74f), MouseFilter = Control.MouseFilterEnum.Ignore });
        var center = new CenterContainer { AnchorRight = 1f, AnchorBottom = 1f };
        _screen.AddChild(center);
        StyleBoxFlat frame = UiTheme.Box(UiTheme.Ink, UiTheme.Bronze, 2, 3, 30);
        frame.ShadowColor = new Color(0f, 0f, 0f, 0.7f);
        frame.ShadowSize = 20;
        PanelContainer panel = UiKit.Framed(frame);
        panel.CustomMinimumSize = new Vector2(420f, 0f);
        UiOrnaments.Decorate(panel);
        center.AddChild(panel);
        var column = UiKit.Column(4);
        panel.AddChild(column);
        column.AddChild(UiKit.Label("PAUSED", 36, UiTheme.Gold, UiTheme.Heading, HorizontalAlignment.Center));
        column.AddChild(new UiDivider(22f));
        column.AddChild(MainMenuUI.MenuEntry("RESUME", 20, Resume));
        column.AddChild(MainMenuUI.MenuEntry("SETTINGS", 20, () => AddChild(new SettingsUI())));
        column.AddChild(MainMenuUI.MenuEntry("CODEX & CONTROLS", 20, () => AddChild(new CodexUI())));
        column.AddChild(MainMenuUI.MenuEntry("QUIT TO DESKTOP", 20, () => GetTree().Quit()));
    }

    public override void _ExitTree()
    {
        if (Instance == this) Instance = null;
    }

    // The world holds still while the menu or any game window is up.
    public override void _Process(double delta) => GetTree().Paused = UiWindows.GameActive && (_screen.Visible || UiWindows.AnyOpen);

    public void Open()
    {
        if (!UiWindows.GameActive) return;
        UiWindows.CloseAll();
        UiTooltip.HideAll();
        _screen.Visible = true;
    }

    private void Resume()
    {
        UiTooltip.HideAll();
        _screen.Visible = false;
    }

    public override void _Input(InputEvent @event)
    {
        // Settings and codex sit above this layer and consume their own Escape first.
        if (@event is not InputEventKey { Pressed: true, Echo: false } key || !UiWindows.GameActive) return;
        if (key.Keycode == Key.Escape)
        {
            if (_screen.Visible) Resume();
            else if (!UiWindows.CloseAll()) Open();
        }
        else
        {
            if (_screen.Visible) return;
            if (key.Keycode == Key.E)
            {
                // Opening is done by the town; only closing happens here, while the tree is paused.
                if (!UiWindows.IsOpen(UiWindows.Npc)) return;
                UiWindows.Toggle(UiWindows.Npc);
                GetViewport().SetInputAsHandled();
                return;
            }
            if (GetTree().GetFirstNodeInGroup("player") is PlayerController { IsDead: true }) return;
            string? window = key.Keycode switch
            {
                Key.I => UiWindows.Inventory,
                Key.L => UiWindows.Links,
                Key.P => UiWindows.Passives,
                Key.D => UiWindows.Vault,
                _ => null,
            };
            if (window == null) return;
            UiWindows.Toggle(window);
        }
        GetViewport().SetInputAsHandled();
    }
}
