using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

public partial class PassiveTreeUI : CanvasLayer, IGameWindow
{
    private PlayerProgression? _progression;
    private UiWindow? _window;
    private Label? _summary;
    private PassiveTreeCanvas? _canvas;
    private Control? _viewport;

    public void Setup(PlayerProgression progression)
    {
        _progression = progression;
    }

    public override void _Ready()
    {
        Layer = 20;
        Visible = false;
        ProcessMode = ProcessModeEnum.Always;
        if (_progression == null) return;
        _progression.Changed += RefreshHeader;

        _window = new UiWindow("SIGIL CONSTELLATION", "Drag to pan  ·  Wheel to zoom  ·  Click a lit neighbour to allocate", new Vector2(1500f, 860f), () => SetOpen(false), "CLOSE  [P]");
        AddChild(_window);
        var bar = UiKit.Row(18);
        _window.Body.AddChild(bar);
        _summary = UiKit.Label("", 16, UiTheme.Gold, UiTheme.Bold);
        _summary.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        bar.AddChild(_summary);
        string[] names = { "Power", "Vitality", "Haste", "Mana" };
        for (int i = 0; i < names.Length; i++) bar.AddChild(UiKit.Label($"◆ {names[i]}", 15, PassiveTreeCanvas.StatColors[i], UiTheme.Bold));
        bar.AddChild(UiKit.Button("RECENTER", () => _canvas?.Recenter(), 12, 30f));

        PanelContainer frame = UiKit.Framed(UiTheme.Box(new Color(0.012f, 0.012f, 0.022f), UiTheme.Faint, 1, 2, 2));
        frame.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
        _window.Body.AddChild(frame);
        _viewport = new Control { ClipContents = true };
        frame.AddChild(_viewport);
        RefreshHeader();
        UiWindows.Register(UiWindows.Passives, this);
    }

    public override void _ExitTree()
    {
        UiWindows.Unregister(UiWindows.Passives, this);
        if (_progression != null) _progression.Changed -= RefreshHeader;
    }

    public bool IsOpen() => Visible;

    public void SetOpen(bool open)
    {
        Visible = open;
        if (!open || _progression == null || _viewport == null) return;
        if (_canvas == null)
        {
            _canvas = new PassiveTreeCanvas();
            _canvas.Setup(_progression);
            _viewport.AddChild(_canvas);
        }
        RefreshHeader();
    }

    private void RefreshHeader()
    {
        if (_progression == null || _summary == null) return;
        _summary.Text = $"{_progression.HeroClass}   ·   Free points: {_progression.PassivePoints}   ·   Power {_progression.PassivePowerRanks}   Vitality {_progression.PassiveVitalityRanks}   Haste {_progression.PassiveHasteRanks}   Mana {_progression.PassiveManaRanks}";
        _canvas?.RefreshNodes();
    }
}

public partial class PassiveTreeCanvas : Control
{
    private sealed class NodeData
    {
        public int Id;
        public int ParentId;
        public PassiveStat Stat;
        public int Ranks;
        public Vector2 Center;
    }

    private PlayerProgression _progression = null!;
    private readonly List<NodeData> _nodes = new();
    private readonly Dictionary<int, NodeData> _byId = new();
    private int _hoveredNodeId = -1;
    private bool _dragging;
    private bool _dragMoved;
    private Vector2 _dragStart;
    private Vector2 _pan;
    private float _zoom = 1f;
    private bool _userMoved;
    private static readonly Vector2 Origin = new(2000f, 2000f);
    public static readonly Color[] StatColors =
    {
        new(1f, 0.48f, 0.24f),
        new(0.46f, 0.86f, 0.44f),
        new(0.45f, 0.74f, 1f),
        new(0.76f, 0.52f, 1f),
    };

    public void Setup(PlayerProgression progression)
    {
        _progression = progression;
        AnchorRight = 1f;
        AnchorBottom = 1f;
        MouseFilter = MouseFilterEnum.Stop;
    }

    public override void _Ready()
    {
        BuildTree();
        MouseExited += () => { _hoveredNodeId = -1; UiTooltip.HideAll(); QueueRedraw(); };
        // The panel gets its real size a frame or more after opening; stay centred until the player moves the view.
        Resized += () => { if (!_userMoved) Recenter(); };
        Callable.From(Recenter).CallDeferred();
    }

    public void Recenter()
    {
        _userMoved = false;
        _zoom = 1f;
        _pan = Size * 0.5f - Origin;
        QueueRedraw();
    }

    private Vector2 ToScreen(Vector2 world) => Origin + _pan + (world - Origin) * _zoom;

    public override void _Draw()
    {
        Vector2 center = ToScreen(Origin);
        // Faint rings mark the depth of the constellation.
        for (int ring = 1; ring <= 11; ring++) DrawArc(center, ring * 160f * _zoom, 0f, Mathf.Tau, 96, new Color(0.45f, 0.4f, 0.65f, 0.09f), 1f, true);
        var bounds = new Rect2(Vector2.Zero, Size).Grow(60f);
        foreach (NodeData node in _nodes)
        {
            if (node.ParentId < 0 || !_byId.TryGetValue(node.ParentId, out NodeData? parent)) continue;
            Vector2 from = ToScreen(parent.Center);
            Vector2 to = ToScreen(node.Center);
            if (!bounds.HasPoint(from) && !bounds.HasPoint(to)) continue;
            bool active = _progression.IsPassiveAllocated(node.Id) && _progression.IsPassiveAllocated(parent.Id);
            if (active) DrawLine(from, to, new Color(1f, 0.82f, 0.45f, 0.25f), 9f * _zoom, true);
            DrawLine(from, to, active ? UiTheme.Gold : new Color(0.33f, 0.30f, 0.38f), active ? 3f : 1.5f, true);
        }

        foreach (NodeData node in _nodes)
        {
            Vector2 at = ToScreen(node.Center);
            if (!bounds.HasPoint(at)) continue;
            bool allocated = _progression.IsPassiveAllocated(node.Id);
            bool available = node.ParentId >= 0 && _progression.CanAllocatePassive(node.Id, node.ParentId);
            Color stat = StatColors[(int)node.Stat];
            float radius = (node.Id == 0 ? 17f : node.Ranks >= 3 ? 12f : 8f) * _zoom;
            if (allocated) DrawCircle(at, radius * 2f, new Color(stat, 0.2f));
            if (available) DrawCircle(at, radius * 1.7f, new Color(1f, 0.9f, 0.6f, 0.18f));
            DrawCircle(at, radius, allocated ? stat : new Color(stat.R * 0.24f, stat.G * 0.24f, stat.B * 0.26f));
            DrawArc(at, radius, 0f, Mathf.Tau, 24, allocated || node.Ranks >= 3 ? UiTheme.Gold : available ? Colors.White : new Color(stat, 0.55f), node.Ranks >= 3 ? 2.5f : 1.3f, true);
            if (node.Ranks >= 3) UiOrnaments.Diamond(this, at, radius * 0.5f, allocated ? Colors.White : new Color(1f, 0.85f, 0.5f, 0.6f));
            if (node.Id == _hoveredNodeId) DrawArc(at, radius + 6f, 0f, Mathf.Tau, 32, Colors.White, 2f, true);
        }
    }

    public void RefreshNodes() => QueueRedraw();

    private void BuildTree()
    {
        var root = new NodeData
        {
            Id = 0,
            ParentId = -1,
            Stat = PassiveStat.Power,
            Ranks = 0,
            Center = new Vector2(2000f, 2000f),
        };
        AddNode(root);

        const int branches = 18;
        const int originalNodesPerBranch = 20;
        const int expansionNodesPerBranch = 36;
        for (int branch = 0; branch < branches; branch++)
        {
            float angle = Mathf.Tau * branch / branches;
            for (int tier = 0; tier < originalNodesPerBranch; tier++)
            {
                int id = 1 + branch * originalNodesPerBranch + tier;
                int parentId = tier == 0 ? 0 : id - 1;
                float radius = 95f + tier * 32f;
                float curve = Mathf.Sin(tier * 0.72f + branch) * 0.04f;
                Vector2 center = new Vector2(2000f, 2000f) + new Vector2(Mathf.Cos(angle + curve), Mathf.Sin(angle + curve)) * radius;
                PassiveStat stat = (PassiveStat)((branch + tier / 5) % 4);
                int ranks = (tier + 1) % 5 == 0 ? 3 : 1;
                var node = new NodeData { Id = id, ParentId = parentId, Stat = stat, Ranks = ranks, Center = center };
                AddNode(node);
            }

            for (int extra = 0; extra < expansionNodesPerBranch; extra++)
            {
                int tier = originalNodesPerBranch + extra;
                int id = 361 + branch * expansionNodesPerBranch + extra;
                int parentId = extra == 0
                    ? 1 + branch * originalNodesPerBranch + originalNodesPerBranch - 1
                    : id - 1;
                float radius = 95f + tier * 32f;
                float curve = Mathf.Sin(tier * 0.72f + branch) * 0.04f;
                Vector2 center = new Vector2(2000f, 2000f) + new Vector2(Mathf.Cos(angle + curve), Mathf.Sin(angle + curve)) * radius;
                PassiveStat stat = (PassiveStat)((branch + tier / 5) % 4);
                int ranks = (tier + 1) % 5 == 0 ? 3 : 1;
                AddNode(new NodeData { Id = id, ParentId = parentId, Stat = stat, Ranks = ranks, Center = center });
            }
        }
    }

    private void AddNode(NodeData node)
    {
        _nodes.Add(node);
        _byId[node.Id] = node;
    }

    public override void _GuiInput(InputEvent @event)
    {
        if (@event is InputEventMouseMotion motion)
        {
            if (_dragging)
            {
                if (motion.Position.DistanceTo(_dragStart) > 5f) _dragMoved = true;
                _pan += motion.Relative;
                _userMoved = true;
                QueueRedraw();
                AcceptEvent();
            }
            int found = FindNodeAt(motion.Position);
            if (found != _hoveredNodeId)
            {
                _hoveredNodeId = found;
                ShowNodeTooltip();
                QueueRedraw();
            }
        }
        else if (@event is InputEventMouseButton { ButtonIndex: MouseButton.WheelUp or MouseButton.WheelDown, Pressed: true } wheel)
        {
            float zoom = Mathf.Clamp(_zoom * (wheel.ButtonIndex == MouseButton.WheelUp ? 1.15f : 1f / 1.15f), 0.3f, 1.8f);
            // Keep the point under the cursor fixed while zooming.
            Vector2 world = Origin + (wheel.Position - _pan - Origin) / _zoom;
            _zoom = zoom;
            _userMoved = true;
            _pan = wheel.Position - Origin - (world - Origin) * _zoom;
            QueueRedraw();
            AcceptEvent();
        }
        else if (@event is InputEventMouseButton { ButtonIndex: MouseButton.Left } click)
        {
            if (click.Pressed)
            {
                _dragging = true;
                _dragMoved = false;
                _dragStart = click.Position;
            }
            else
            {
                if (_dragging && !_dragMoved) Allocate(FindNodeAt(click.Position));
                _dragging = false;
            }
            AcceptEvent();
        }
    }

    private int FindNodeAt(Vector2 position)
    {
        int closestId = -1;
        float closestDistance = Mathf.Max(10f, 18f * _zoom);
        foreach (NodeData node in _nodes)
        {
            float distance = position.DistanceTo(ToScreen(node.Center));
            if (distance <= closestDistance)
            {
                closestDistance = distance;
                closestId = node.Id;
            }
        }
        return closestId;
    }

    private void ShowNodeTooltip()
    {
        if (!_byId.TryGetValue(_hoveredNodeId, out NodeData? node)) { UiTooltip.HideAll(); return; }
        UiTooltip.Show(this, () => UiTooltip.Card(BuildTooltip(node), StatColors[(int)node.Stat], 290f));
    }

    private void Allocate(int nodeId)
    {
        if (!_byId.TryGetValue(nodeId, out NodeData? node) || node.ParentId < 0) return;
        _progression.AllocatePassive(node.Id, node.ParentId, node.Stat, node.Ranks);
        ShowNodeTooltip();
        RefreshNodes();
    }

    private string BuildTooltip(NodeData node)
    {
        if (node.Id == 0)
        {
            return "[b]Origin[/b]\nThe centre of your Sigil Constellation. Every path starts here.";
        }
        string effect = node.Stat switch
        {
            PassiveStat.Power => $"+{node.Ranks * 0.5f:0.0}% damage",
            PassiveStat.Vitality => $"+{node.Ranks * 3} maximum health",
            PassiveStat.Haste => $"-{node.Ranks * 0.2f:0.0}% cooldowns",
            _ => $"+{node.Ranks * 2} maximum mana",
        };
        bool allocated = _progression.IsPassiveAllocated(node.Id);
        bool parentAllocated = _progression.IsPassiveAllocated(node.ParentId);
        string status = allocated
            ? $"[color={UiKit.Hex(UiTheme.Gold)}]Allocated[/color]"
            : !parentAllocated ? $"[color={UiKit.Hex(UiTheme.Muted)}]Allocate the node before it first[/color]"
            : _progression.PassivePoints <= 0 ? $"[color={UiKit.Hex(UiTheme.Muted)}]Needs 1 passive point[/color]"
            : $"[color={UiKit.Hex(UiTheme.Good)}]Click to allocate (1 point)[/color]";
        string title = node.Ranks >= 3 ? "Milestone" : "Passive";
        return $"[b]{title} of {node.Stat}[/b]\n{effect}\n\n{status}";
    }
}
