using System;
using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Settings window shared by the title screen and the pause menu. Changes apply and save at once.</summary>
public partial class SettingsUI : CanvasLayer
{
    public SettingsUI()
    {
        Layer = 125;
        ProcessMode = ProcessModeEnum.Always;
    }

    public override void _Ready()
    {
        var window = new UiWindow("SETTINGS", "Saved automatically", new Vector2(620f, 560f), QueueFree, "BACK  [ESC]");
        AddChild(window);
        var grid = new GridContainer { Columns = 2 };
        grid.AddThemeConstantOverride("h_separation", 30);
        grid.AddThemeConstantOverride("v_separation", 12);
        window.Body.AddChild(grid);

        OptionButton? resolution = null;
        AddOption(grid, "Display", new[] { "Windowed", "Fullscreen" }, GameSettings.Fullscreen ? 1 : 0, index =>
        {
            GameSettings.Fullscreen = index == 1;
            if (resolution != null) resolution.Disabled = GameSettings.Fullscreen;
        });

        var sizes = new List<Vector2I>(GameSettings.Resolutions);
        if (!sizes.Contains(GameSettings.Resolution)) sizes.Add(GameSettings.Resolution);
        resolution = AddOption(grid, "Window size", sizes.ConvertAll(size => $"{size.X} × {size.Y}").ToArray(), sizes.IndexOf(GameSettings.Resolution), index => GameSettings.Resolution = sizes[index]);
        resolution.Disabled = GameSettings.Fullscreen;

        AddScale(grid, "Interface scale", GameSettings.UiScales, GameSettings.UiScale, value => GameSettings.UiScale = value);
        AddScale(grid, "3D render scale", GameSettings.RenderScales, GameSettings.RenderScale, value => GameSettings.RenderScale = value);
        AddOption(grid, "Vertical sync", new[] { "Off", "On" }, GameSettings.VSync ? 1 : 0, index => GameSettings.VSync = index == 1);
        AddOption(grid, "Screen shake", new[] { "Off", "On" }, GameSettings.ScreenShake ? 1 : 0, index => GameSettings.ScreenShake = index == 1);
        AddOption(grid, "World detail (next launch)", new[] { "Low", "Medium", "High" }, (int)WorldSettings.Quality, index => WorldSettings.Save((GraphicsQuality)index));
    }

    private OptionButton AddOption(GridContainer grid, string name, string[] items, int selected, Action<int> set)
    {
        Label label = UiKit.Label(name, 18, UiTheme.Text, UiTheme.Bold);
        label.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        grid.AddChild(label);
        var option = new OptionButton { CustomMinimumSize = new Vector2(280f, 40f), FocusMode = Control.FocusModeEnum.None };
        foreach (string item in items) option.AddItem(item);
        option.Selected = Mathf.Max(0, selected);
        option.ItemSelected += index =>
        {
            set((int)index);
            GameSettings.Apply(this);
            GameSettings.Save();
        };
        grid.AddChild(option);
        return option;
    }

    private void AddScale(GridContainer grid, string name, float[] values, float current, Action<float> set)
    {
        int selected = 0;
        var names = new string[values.Length];
        for (int i = 0; i < values.Length; i++)
        {
            names[i] = $"{values[i] * 100f:0}%";
            if (Mathf.Abs(values[i] - current) < Mathf.Abs(values[selected] - current)) selected = i;
        }
        AddOption(grid, name, names, selected, index => set(values[index]));
    }

    public override void _Input(InputEvent @event)
    {
        if (@event is InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape })
        {
            GetViewport().SetInputAsHandled();
            QueueFree();
        }
    }
}
