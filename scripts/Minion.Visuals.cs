using Godot;

namespace Sigilwoven;

/// <summary>Summon models: one per summoning skill, facing where they move or strike.</summary>
public partial class Minion
{
    private CharacterModel? _model;
    private float _strikeLeft;

    private void BuildVisual()
    {
        string name = _skill?.Id switch
        {
            "bone_golem" => "minion_golem",
            "raise_legion" => "minion_servant",
            "dread_hound" => "minion_hound",
            "ember_imp" => "minion_imp",
            "frost_spider" => "minion_spider",
            "phoenix" => "minion_phoenix",
            "lightning_wisp" => "minion_wisp",
            _ => "minion_elemental",
        };
        _model = CharacterModel.Load(name);
        if (_model == null) return;
        AddChild(_model);
        _model.Play("Idle");
        if (_resolved != null && _resolved.LightningForm)
        {
            // Lightning form: charged outline and glow.
            _model.SetTint(new Color(0.4f, 1f, 1f), 1f);
            AddChild(new OmniLight3D { LightColor = new Color(0.45f, 0.95f, 1f), LightEnergy = 1.2f, OmniRange = 3f, Position = new Vector3(0f, 1.4f, 0f) });
        }
    }

    private void PlayStrike()
    {
        _strikeLeft = 0.55f;
        _model?.Play("Attack", 1.1f, restart: true, blend: 0.07f);
    }

    private void AnimateVisual(float delta, Vector3 moveDir, Enemy? target)
    {
        if (_model == null) return;
        Vector3 facing = moveDir;
        if (facing.LengthSquared() < 0.01f && target != null && IsInstanceValid(target)) facing = target.GlobalPosition - GlobalPosition;
        if (new Vector2(facing.X, facing.Z).LengthSquared() > 0.01f)
        {
            float yaw = Mathf.Atan2(facing.X, facing.Z);
            _model.Rotation = new Vector3(0f, Mathf.LerpAngle(_model.Rotation.Y, yaw, Mathf.Min(1f, delta * 12f)), 0f);
        }
        _strikeLeft = Mathf.Max(0f, _strikeLeft - delta);
        if (_strikeLeft > 0f) return;
        _model.Play(moveDir.LengthSquared() > 0.01f ? "Walk" : "Idle");
    }
}
