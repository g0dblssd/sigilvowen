using Godot;

namespace Sigilwoven;

/// <summary>Ritual focal point: stone dais, floating crystal and orbiting rune stones.</summary>
public partial class CrystalTotem : Node3D
{
    private Node3D? _crystal;
    private Node3D? _sigilRing;
    private OmniLight3D? _light;
    private float _age;
    private bool _placed;

    public override void _Ready()
    {
        if (CharacterModel.Load("prop_totem_base") is CharacterModel dais) AddChild(dais);
        _crystal = CharacterModel.Load("prop_totem_crystal");
        if (_crystal != null)
        {
            _crystal.Position = new Vector3(0f, 1.75f, 0f);
            AddChild(_crystal);
        }

        _light = new OmniLight3D { LightColor = new Color(0.2f, 0.7f, 1f), LightEnergy = 2.6f, OmniRange = 8f };
        _light.Position = new Vector3(0f, 2.2f, 0f);
        AddChild(_light);

        _sigilRing = new Node3D();
        AddChild(_sigilRing);
        for (int i = 0; i < 6; i++)
        {
            if (CharacterModel.Load("prop_totem_shard") is not CharacterModel shard) break;
            float angle = Mathf.Tau * i / 6f;
            shard.Position = new Vector3(Mathf.Cos(angle) * 1.45f, 1.0f + (i % 2) * 0.35f, Mathf.Sin(angle) * 1.45f);
            shard.Rotation = new Vector3(0f, -angle + Mathf.Pi * 0.5f, 0f);
            _sigilRing.AddChild(shard);
        }
    }

    public override void _Process(double delta)
    {
        if (!_placed)
        {
            // The player spawns (and is reborn) at the origin: stand beside it, not on it.
            _placed = true;
            if (new Vector2(Position.X, Position.Z).Length() < 1.5f) Position += new Vector3(-3.4f, 0f, -2.2f);
        }
        _age += (float)delta;
        _crystal?.RotateY(0.45f * (float)delta);
        if (_crystal != null) _crystal.Position = new Vector3(0f, 1.75f + Mathf.Sin(_age * 1.4f) * 0.1f, 0f);
        if (_sigilRing != null)
        {
            _sigilRing.RotateY(0.6f * (float)delta);
            _sigilRing.Position = new Vector3(0f, Mathf.Sin(_age * 2f) * 0.1f, 0f);
        }
        if (_light != null) _light.LightEnergy = 2.4f + Mathf.Sin(_age * 2.5f) * 0.6f;
    }
}
