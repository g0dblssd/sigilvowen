using Godot;

namespace Sigilwoven;

/// <summary>Hero model, animation selection and hit flashes.</summary>
public partial class PlayerController
{
    // Ground speed, in metres per second, at which the Run clip does not slide.
    private const float RunClipSpeed = 3.6f;

    private CharacterModel? _heroModel;
    private Node3D? _visualRoot;
    private float _actionAnimationLeft;
    private float _lastSeenHealth;
    private Vector3 _visualBaseScale = Vector3.One;

    private void BuildHeroVisual()
    {
        _visualRoot = new Node3D();
        AddChild(_visualRoot);
        // A soft personal light, as in most isometric ARPGs, so the hero never sinks into the night.
        _visualRoot.AddChild(new OmniLight3D
        {
            Position = new Vector3(0f, 2.9f, 1.6f),
            LightColor = new Color(1f, 0.86f, 0.68f),
            LightEnergy = 5.5f,
            LightSpecular = 0.7f,
            OmniRange = 8f,
            OmniAttenuation = 1.3f,
            ShadowEnabled = false,
        });
        _heroModel = CharacterModel.Load("hero_" + Progression.HeroClass.ToString().ToLowerInvariant());
        if (_heroModel == null) return;
        _visualRoot.AddChild(_heroModel);
        _heroModel.Play("Idle");
    }

    private void RebuildHeroVisual()
    {
        if (_visualRoot != null && IsInstanceValid(_visualRoot)) _visualRoot.QueueFree();
        _visualRoot = null;
        _heroModel = null;
        BuildHeroVisual();
    }

    private bool UsesBow => Progression.HeroClass == HeroClass.Warden;

    private void PlayAction(string clip, float duration)
    {
        if (_heroModel == null || _isDead) return;
        _actionAnimationLeft = duration;
        float length = clip == "Cast" ? 22f / 30f : 18f / 30f;
        _heroModel.Play(clip, Mathf.Clamp(length / duration, 0.8f, 1.8f), restart: true, blend: 0.07f);
    }

    /// <summary>Primary attack: bows and melee weapons swing or draw, casters gesture.</summary>
    public void PlayCastAnimation()
    {
        bool spell = Progression.HeroClass is HeroClass.Aetherist or HeroClass.Necromancer;
        PlayAction(spell ? "Cast" : "Attack", 0.45f);
    }

    public void PlaySkillAnimation(SkillData skill)
    {
        bool spell = skill.Type is SkillType.Projectile or SkillType.Summon or SkillType.Buff;
        PlayAction(spell && !UsesBow ? "Cast" : "Attack", Mathf.Max(0.45f, skill.CastTime + 0.24f));
    }

    private void AnimateHero(float delta, bool moving)
    {
        if (_heroModel == null) return;
        bool hurt = Health < _lastSeenHealth - MaxHealth * 0.04f;
        _lastSeenHealth = Health;
        if (_isDead) return;
        if (hurt && _actionAnimationLeft <= 0f) PlayAction("Hit", 0.3f);
        if (_actionAnimationLeft > 0f) return;
        float speed = new Vector2(Velocity.X, Velocity.Z).Length();
        if (moving && speed > 0.5f) _heroModel.Play("Run", speed / RunClipSpeed);
        else _heroModel.Play("Idle");
    }

    private void FlashBody(Color flash) => _heroModel?.Flash(flash, 0.16f);
}
