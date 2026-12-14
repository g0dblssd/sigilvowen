using System;
using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>A dormant group that enters combat together when the player approaches.</summary>
public partial class MobPack : Node3D
{
    private readonly List<Enemy> _members = new();
    private PlayerController? _player;
    private Label3D? _label;
    private MeshInstance3D? _ring;
    private ShaderMaterial? _ringMaterial;
    private float _activationRadius = 5f;
    private bool _showEncounterMarker = true;
    private bool _active;
    private bool _cleared;

    public string PackName { get; private set; } = "HOSTILE PACK";
    public bool IsActive => _active;
    public bool IsCleared => _cleared;
    public event Action<MobPack>? Activated;
    public event Action<MobPack>? Cleared;

    public void Setup(PlayerController player, string packName, float activationRadius = 5f, bool showEncounterMarker = true)
    {
        _player = player;
        PackName = packName;
        _activationRadius = activationRadius;
        _showEncounterMarker = showEncounterMarker;
        if (_label != null)
        {
            _label.Text = $"{PackName}  •  DORMANT";
        }
    }

    public Enemy AddMember(float baseHp, EnemyArchetype archetype, Vector3 localPosition, EliteModifier eliteModifier = EliteModifier.None)
    {
        var enemy = new Enemy();
        enemy.Configure(baseHp, false, archetype);
        enemy.ConfigureElite(eliteModifier);
        enemy.Aggroed += OnMemberAggroed;
        AddChild(enemy);
        enemy.Position = localPosition;
        _members.Add(enemy);
        return enemy;
    }

    public override void _Ready()
    {
        if (!_showEncounterMarker)
        {
            return;
        }
        _ringMaterial = WorldMaterials.Sigil(new Color(0.85f, 0.08f, 0.1f, 0.38f), 0.9f, 0.02f, 48f, 0.1f);
        _ring = WorldMaterials.SigilDisc(_activationRadius, _ringMaterial, 0.07f);
        AddChild(_ring);

        _label = new Label3D
        {
            Text = $"{PackName}  •  DORMANT",
            Font = UiTheme.Heading,
            FontSize = 42,
            OutlineSize = 10,
            Modulate = new Color(0.72f, 0.42f, 0.36f),
            Position = new Vector3(0f, 0.35f, 0f),
        };
        AddChild(_label);
    }

    public override void _Process(double delta)
    {
        if (_cleared || _player == null || !IsInstanceValid(_player))
        {
            return;
        }

        if (!_active && GlobalPosition.DistanceTo(_player.GlobalPosition) <= _activationRadius)
        {
            Activate();
        }
        if (_active && !HasLivingMembers())
        {
            _cleared = true;
            Cleared?.Invoke(this);
            QueueFree();
            return;
        }
    }

    private void Activate()
    {
        if (_active || _player == null)
        {
            return;
        }
        _active = true;
        foreach (Enemy enemy in _members)
        {
            if (IsInstanceValid(enemy) && !enemy.IsQueuedForDeletion())
            {
                enemy.JoinAmbush(_player);
            }
        }
        if (_label != null)
        {
            _label.Text = $"{PackName}  •  ENGAGED";
            _label.Modulate = new Color(1f, 0.75f, 0.25f);
        }
        if (_ringMaterial != null)
        {
            _ringMaterial.SetShaderParameter("color", new Color(1f, 0.42f, 0.05f, 0.5f));
            _ringMaterial.SetShaderParameter("energy", 1.2f);
        }
        _player.SetObjectiveStatus($"ENGAGED  •  {PackName}");
        Activated?.Invoke(this);
    }

    private void OnMemberAggroed(Enemy enemy)
    {
        Activate();
    }

    private bool HasLivingMembers()
    {
        foreach (Enemy enemy in _members)
        {
            if (IsInstanceValid(enemy) && !enemy.IsQueuedForDeletion())
            {
                return true;
            }
        }
        return false;
    }
}
