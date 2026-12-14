using Godot;

namespace Sigilwoven;

/// <summary>Owns the scenery and swaps between the surface and the vault when a raid starts or ends.</summary>
public partial class WorldRoot : Node3D
{
    private const double LootGrace = 7.0;

    private Atmosphere? _atmosphere;
    private SurfaceWorld? _surface;
    private VaultWorld? _vault;
    private PlayerController? _player;
    private DungeonController? _dungeon;
    private Node3D? _town, _dummy, _shrine;
    private OmniLight3D? _heroLight;
    private ColorRect? _fade;
    private bool _inVault;
    private int _floorShown = 1;
    private double _returnIn = -1.0;

    public override void _Ready()
    {
        ulong start = Time.GetTicksMsec();
        WorldMaterials.EnsureGlobals();
        WorldLayout.InVault = false; // static: survives a scene reload
        _atmosphere = new Atmosphere();
        AddChild(_atmosphere);
        _surface = new SurfaceWorld();
        AddChild(_surface);
        _surface.Build();
        GD.Print($"[World] Surface built in {Time.GetTicksMsec() - start} ms ({WorldSettings.Quality}).");

        _heroLight = new OmniLight3D { LightColor = new Color(1f, 0.82f, 0.62f), LightEnergy = 1.6f, OmniRange = 9f, OmniAttenuation = 1.2f };
        AddChild(_heroLight);

        var layer = new CanvasLayer { Layer = 1 };
        _fade = new ColorRect { Color = new Color(0f, 0f, 0f, 0f), MouseFilter = Control.MouseFilterEnum.Ignore };
        _fade.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        layer.AddChild(_fade);
        AddChild(layer);
    }

    public void Bind(PlayerController player, DungeonController dungeon, Node3D town, Node3D dummy)
    {
        _player = player;
        _dungeon = dungeon;
        _town = town;
        _dummy = dummy;
        dungeon.RaidStateChanged += OnRaidStateChanged;
    }

    public override void _Process(double delta)
    {
        if (_player == null) return;
        Vector3 hero = _player.GlobalPosition;
        RenderingServer.GlobalShaderParameterSet("player_pos", hero);
        _atmosphere?.Follow(hero);
        if (_heroLight != null) _heroLight.GlobalPosition = hero + new Vector3(0f, 3.2f, 1.4f);
        if (!_inVault) return;
        if (_dungeon != null && _returnIn < 0.0 && _dungeon.CurrentFloor != _floorShown && _dungeon.CurrentFloor > 0)
        {
            _floorShown = _dungeon.CurrentFloor;
            _vault?.SetFloor(_floorShown);
            _atmosphere?.ApplyVault(_floorShown);
            Flash(0.85f, 0.9f);
        }
        if (_returnIn >= 0.0)
        {
            _returnIn -= delta;
            if (_returnIn < 0.0) ShowSurface();
        }
    }

    private void OnRaidStateChanged(bool running)
    {
        if (running)
        {
            _returnIn = -1.0;
            ShowVault();
        }
        else if (_inVault)
        {
            // Leave time to gather the guardian's relics before the vault closes.
            _returnIn = LootGrace;
            _player?.ShowCombatMessage("THE VAULT WILL RELEASE YOU SHORTLY");
        }
    }

    private void ShowVault()
    {
        if (_vault == null)
        {
            _vault = new VaultWorld();
            AddChild(_vault);
            _vault.Build();
        }
        else Enable(_vault, true);
        _inVault = WorldLayout.InVault = true;
        _floorShown = 1;
        _vault.SetFloor(1);
        SetSurfaceActive(false);
        _atmosphere?.ApplyVault(1);
        Flash(1f, 1.1f);
    }

    private void ShowSurface()
    {
        _inVault = WorldLayout.InVault = false;
        if (_vault != null) Enable(_vault, false);
        SetSurfaceActive(true);
        _atmosphere?.ApplySurface();
        Flash(1f, 1.1f);
    }

    private void SetSurfaceActive(bool active)
    {
        if (_surface != null) Enable(_surface, active);
        if (_town != null) Enable(_town, active);
        if (_shrine == null) _shrine = GetParent().GetNodeOrNull<Node3D>("VaultShrine");
        if (_shrine != null) _shrine.Visible = active;
        if (_dummy == null || !IsInstanceValid(_dummy)) return;
        Enable(_dummy, active);
        if (active) _dummy.AddToGroup("enemies");
        else _dummy.RemoveFromGroup("enemies");
    }

    private static void Enable(Node3D node, bool on)
    {
        node.Visible = on;
        // Disabled process mode also pulls collision bodies out of the physics space.
        node.ProcessMode = on ? ProcessModeEnum.Inherit : ProcessModeEnum.Disabled;
        NavigationRegion3D? navigation = node switch { SurfaceWorld s => s.Navigation, VaultWorld v => v.Navigation, _ => null };
        if (navigation != null) navigation.Enabled = on;
    }

    private void Flash(float alpha, float seconds)
    {
        if (_fade == null) return;
        _fade.Color = new Color(0f, 0f, 0f, alpha);
        CreateTween().TweenProperty(_fade, "color:a", 0f, seconds).SetEase(Tween.EaseType.In).SetTrans(Tween.TransitionType.Quad);
    }
}
