using System;
using Godot;

namespace Sigilwoven;

/// <summary>Seven full-height portraits; the chosen path shows its story and signature skills.</summary>
public partial class ClassSelectionUI : CanvasLayer
{
    private readonly PlayerController _player;
    private HeroClass _selected;
    private readonly ClassCard[] _cards = new ClassCard[Enum.GetValues<HeroClass>().Length];
    private Label _name = null!;
    private Label _description = null!;
    private HBoxContainer _skills = null!;
    private Control? _screen;
    public event Action? Confirmed;

    public ClassSelectionUI(PlayerController player)
    {
        _player = player;
        _selected = player.Progression.HeroClass;
        Layer = 100;
        Visible = false;
    }

    public override void _Ready()
    {
        UiWindows.GameActive = false;
        BuildScreen();
        SelectClass(_selected);
    }

    public void ShowSelection()
    {
        Visible = true;
        SelectClass(_player.Progression.HeroClass);
        if (_screen != null)
        {
            _screen.Modulate = new Color(1f, 1f, 1f, 0f);
            _screen.CreateTween().TweenProperty(_screen, "modulate:a", 1f, 0.35f);
        }
        if (DisplayServer.GetName() == "headless") ConfirmSelection();
    }

    private void BuildScreen()
    {
        _screen = new Control { AnchorRight = 1f, AnchorBottom = 1f, MouseFilter = Control.MouseFilterEnum.Stop };
        UiTheme.Apply(_screen);
        AddChild(_screen);
        _screen.AddChild(new TextureRect
        {
            AnchorRight = 1f, AnchorBottom = 1f,
            Texture = GD.Load<Texture2D>("res://assets/ui/main-menu-background-v2.png"),
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.KeepAspectCovered,
            MouseFilter = Control.MouseFilterEnum.Ignore,
        });
        _screen.AddChild(new ColorRect { AnchorRight = 1f, AnchorBottom = 1f, Color = new Color(0.012f, 0.009f, 0.010f, 0.86f), MouseFilter = Control.MouseFilterEnum.Ignore });
        _screen.AddChild(new UiEmbers());

        var margin = new MarginContainer { AnchorRight = 1f, AnchorBottom = 1f };
        margin.AddThemeConstantOverride("margin_left", 30);
        margin.AddThemeConstantOverride("margin_right", 30);
        margin.AddThemeConstantOverride("margin_top", 18);
        margin.AddThemeConstantOverride("margin_bottom", 18);
        _screen.AddChild(margin);
        var root = UiKit.Column(8);
        margin.AddChild(root);
        root.AddChild(UiKit.Label("CHOOSE YOUR WOVEN PATH", 34, UiTheme.Gold, UiTheme.Heading, HorizontalAlignment.Center));
        root.AddChild(new UiDivider());
        root.AddChild(UiKit.Label("Your class hotbar awakens by level 30. Skills grow through use, and Paragon begins at 300.", 15, UiTheme.Muted, null, HorizontalAlignment.Center));

        var row = UiKit.Row(8);
        row.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
        root.AddChild(row);
        foreach (HeroClass heroClass in Enum.GetValues<HeroClass>())
        {
            var card = new ClassCard(heroClass);
            card.Chosen = () => SelectClass(heroClass);
            row.AddChild(card);
            _cards[(int)heroClass] = card;
        }

        var detail = UiKit.Row(24);
        detail.CustomMinimumSize = new Vector2(0f, 104f);
        root.AddChild(detail);
        var story = UiKit.Column(4);
        story.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        story.Alignment = BoxContainer.AlignmentMode.Center;
        detail.AddChild(story);
        _name = UiKit.Label("", 26, UiTheme.Gold, UiTheme.Heading);
        story.AddChild(_name);
        _description = UiKit.Wrapped("", 17, UiTheme.Text, 300f);
        story.AddChild(_description);
        _skills = UiKit.Row(10);
        _skills.Alignment = BoxContainer.AlignmentMode.End;
        detail.AddChild(_skills);

        var footer = new CenterContainer();
        root.AddChild(footer);
        Button confirm = UiKit.Button("BIND THIS PATH", ConfirmSelection, 21, 54f);
        confirm.CustomMinimumSize = new Vector2(440f, 54f);
        confirm.AddThemeStyleboxOverride("normal", UiTheme.Box(new Color(0.26f, 0.09f, 0.05f, 0.95f), UiTheme.Bronze, 2, 2, 10));
        confirm.AddThemeStyleboxOverride("hover", UiTheme.Box(new Color(0.42f, 0.15f, 0.07f, 0.98f), UiTheme.Gold, 2, 2, 10));
        UiOrnaments.Decorate(confirm, 16f, false, UiTheme.Gold);
        footer.AddChild(confirm);
    }

    private void SelectClass(HeroClass heroClass)
    {
        _selected = heroClass;
        foreach (ClassCard card in _cards) card?.SetChosen(card.HeroClass == heroClass);
        if (_name == null) return;
        _name.Text = heroClass.ToString().ToUpperInvariant();
        _name.AddThemeColorOverride("font_color", SkillInfo.ClassColor(heroClass));
        _description.Text = SkillInfo.ClassDescription(heroClass);
        UiKit.Clear(_skills);
        foreach (SkillData skill in SkillCatalog.All.FindAll(s => s.RequiredClass == heroClass))
        {
            var column = UiKit.Column(2);
            column.CustomMinimumSize = new Vector2(104f, 0f);
            PanelContainer frame = UiKit.Framed(UiTheme.Box(UiTheme.Deep, SkillInfo.ClassColor(heroClass).Darkened(0.25f), 2, 2, 3));
            frame.SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter;
            TextureRect icon = UiKit.Icon(SkillIconCatalog.Get(skill.Id), new Vector2(62f, 62f));
            icon.Modulate = new Color(1.3f, 1.25f, 1.18f);
            frame.AddChild(icon);
            UiTooltip.Attach(frame, () => UiTooltip.Card(SkillInfo.Tooltip(skill, Array.Empty<SkillLinkData>(), null, $"[color={UiKit.Hex(UiTheme.Muted)}]Unlocks at level {ClassLoadouts.RequiredLevel(heroClass, skill.Id, PlayerProgression.MaxLevel)}.[/color]"), SkillInfo.ElementColor(skill.DamageElement)));
            column.AddChild(frame);
            Label caption = UiKit.Label(skill.DisplayName, 12, UiTheme.Muted, UiTheme.Bold, HorizontalAlignment.Center);
            caption.AutowrapMode = TextServer.AutowrapMode.WordSmart;
            column.AddChild(caption);
            _skills.AddChild(column);
        }
    }

    private void ConfirmSelection()
    {
        UiTooltip.HideAll();
        _player.ConfirmClassSelection(_selected);
        UiWindows.GameActive = true;
        Visible = false;
        Confirmed?.Invoke();
        QueueFree();
    }
}

public partial class ClassCard : Control
{
    public HeroClass HeroClass { get; }
    public Action? Chosen;
    private readonly Texture2D _portrait;
    private bool _chosen;
    private float _glow;
    private bool _hovered;

    public ClassCard(HeroClass heroClass)
    {
        HeroClass = heroClass;
        _portrait = SkillInfo.Portrait(heroClass);
        SizeFlagsHorizontal = SizeFlags.ExpandFill;
        SizeFlagsVertical = SizeFlags.ExpandFill;
        ClipContents = true;
        MouseDefaultCursorShape = CursorShape.PointingHand;
        MouseEntered += () => _hovered = true;
        MouseExited += () => _hovered = false;
    }

    public void SetChosen(bool chosen)
    {
        _chosen = chosen;
        QueueRedraw();
    }

    public override void _Process(double delta)
    {
        float target = _chosen ? 1f : _hovered ? 0.55f : 0f;
        if (Mathf.IsEqualApprox(_glow, target)) return;
        _glow = Mathf.MoveToward(_glow, target, (float)delta * 4f);
        QueueRedraw();
    }

    public override void _GuiInput(InputEvent @event)
    {
        if (@event is not InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left }) return;
        AcceptEvent();
        Chosen?.Invoke();
    }

    public override void _Draw()
    {
        // Every portrait is cover-fitted to the same card, so all figures share one scale.
        var source = (AtlasTexture)_portrait;
        Rect2 region = source.Region;
        float aspect = Size.X / Mathf.Max(1f, Size.Y);
        Vector2 crop = region.Size.X / region.Size.Y > aspect ? new Vector2(region.Size.Y * aspect, region.Size.Y) : new Vector2(region.Size.X, region.Size.X / aspect);
        var from = new Rect2(region.Position + new Vector2((region.Size.X - crop.X) * 0.5f, 0f), crop);
        float light = 0.68f + 0.55f * _glow;
        DrawTextureRectRegion(source.Atlas, new Rect2(Vector2.Zero, Size), from, new Color(light, light, light));

        Color color = SkillInfo.ClassColor(HeroClass);
        float shadeTop = Size.Y - 100f;
        DrawPolygon(new[] { new Vector2(0f, shadeTop), new Vector2(Size.X, shadeTop), Size, new Vector2(0f, Size.Y) },
            new[] { new Color(0f, 0f, 0f, 0f), new Color(0f, 0f, 0f, 0f), new Color(0f, 0f, 0f, 0.97f), new Color(0f, 0f, 0f, 0.97f) });
        if (_glow > 0f)
        {
            DrawPolygon(new[] { new Vector2(0f, Size.Y * 0.62f), new Vector2(Size.X, Size.Y * 0.62f), Size, new Vector2(0f, Size.Y) },
                new[] { new Color(color, 0f), new Color(color, 0f), new Color(color, 0.33f * _glow), new Color(color, 0.33f * _glow) });
        }

        int nameSize = 17;
        string title = HeroClass.ToString().ToUpperInvariant();
        while (nameSize > 11 && UiTheme.Heading.GetStringSize(title, HorizontalAlignment.Left, -1f, nameSize).X > Size.X - 12f) nameSize--;
        UiOrnaments.Text(this, UiTheme.Heading, new Vector2(0f, Size.Y - 34f), title, nameSize, _chosen ? UiTheme.Gold : UiTheme.Text, Size.X, HorizontalAlignment.Center);
        UiOrnaments.Text(this, UiTheme.Body, new Vector2(0f, Size.Y - 14f), SkillInfo.ClassTagline(HeroClass), 13, color, Size.X, HorizontalAlignment.Center);

        DrawRect(new Rect2(Vector2.One, Size - Vector2.One * 2f), _chosen ? UiTheme.Gold : new Color(UiTheme.Bronze, 0.35f + 0.4f * _glow), false, _chosen ? 3f : 1f);
        if (_chosen) UiOrnaments.Frame(this, new Rect2(Vector2.Zero, Size), UiTheme.Gold, 24f, true);
    }
}
