using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

public interface IGameWindow
{
    bool IsOpen();
    void SetOpen(bool open);
}

/// <summary>One-window-at-a-time registry for the in-game screens (inventory, links, passives, vault, NPCs).</summary>
public static class UiWindows
{
    public const string Inventory = "inventory";
    public const string Links = "links";
    public const string Passives = "passives";
    public const string Vault = "vault";
    public const string Npc = "npc";

    private static readonly Dictionary<string, IGameWindow> Windows = new();

    /// <summary>False on the title and class selection screens.</summary>
    public static bool GameActive { get; set; }

    public static void Register(string id, IGameWindow window) => Windows[id] = window;

    public static void Unregister(string id, IGameWindow window)
    {
        if (Windows.TryGetValue(id, out IGameWindow? current) && current == window) Windows.Remove(id);
    }

    public static bool AnyOpen
    {
        get
        {
            foreach (IGameWindow window in Windows.Values)
            {
                if (window.IsOpen()) return true;
            }
            return false;
        }
    }

    public static bool IsOpen(string id) => Windows.TryGetValue(id, out IGameWindow? window) && window.IsOpen();

    public static void Open(string id)
    {
        if (!GameActive || !Windows.TryGetValue(id, out IGameWindow? target)) return;
        foreach (IGameWindow window in Windows.Values)
        {
            if (window != target && window.IsOpen()) window.SetOpen(false);
        }
        UiTooltip.HideAll();
        target.SetOpen(true);
    }

    public static void Toggle(string id)
    {
        if (!Windows.TryGetValue(id, out IGameWindow? target)) return;
        if (target.IsOpen()) Close(target);
        else Open(id);
    }

    private static void Close(IGameWindow window)
    {
        UiTooltip.HideAll();
        window.SetOpen(false);
    }

    public static bool CloseAll()
    {
        bool closed = false;
        foreach (IGameWindow window in Windows.Values)
        {
            if (!window.IsOpen()) continue;
            Close(window);
            closed = true;
        }
        return closed;
    }
}
