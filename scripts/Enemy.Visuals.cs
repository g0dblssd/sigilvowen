using Godot;

namespace Sigilwoven;

/// <summary>Enemy model, animation selection, elite dressing and hit flashes.</summary>
public partial class Enemy
{
    // Ground speeds at which the clips do not slide, for a 1.86 m body.
    private const float WalkClipSpeed = 1.5f;
    private const float RunClipSpeed = 3.6f;

    private CharacterModel? _model;
    private CharacterModel? _modelAnimator;

    private void BuildVisual(float height)
    {
        _model = CharacterModel.Load(_isTrainingDummy ? "prop_dummy" : "enemy_" + _archetype.ToString().ToLowerInvariant());
        if (_model == null) return;
        AddChild(_model);
        _bodyBaseY = height * 0.5f;
        if (_isTrainingDummy) return;
        _modelAnimator = _model;
        _model.Play("Idle");
        // Desynchronise idle loops across a pack.
        _animationTime = GD.Randf() * 6f;
    }

    /// <summary>Maps the gameplay code's clip requests onto the generated clip set.</summary>
    private void PlayModelAnimation(string animationName, bool force = false)
    {
        if (_model == null) return;
        bool archer = _archetype == EnemyArchetype.SkeletonArcher;
        string clip = animationName switch
        {
            "CharacterArmature|Punch" => "Attack",
            "CharacterArmature|Shoot_OneHanded" => archer ? "Attack" : "Cast",
            "CharacterArmature|RecieveHit" => "Hit",
            "CharacterArmature|Defeat" => "Death",
            _ => "Idle",
        };
        // A hit reaction never cancels a swing that is already telegraphed.
        if (clip == "Hit" && (_meleeWindup > 0f || _rangedWindup > 0f)) return;
        // The Attack clip connects after 0.36 s; slow it down for heavy windups.
        float speed = clip switch
        {
            "Attack" when _archetype == EnemyArchetype.Brute => 0.6f,
            "Attack" when _archetype == EnemyArchetype.Guardian => 0.48f,
            "Attack" when archer => 0.85f,
            "Cast" => 1.15f,
            _ => 1f,
        };
        _model.Play(clip, speed, restart: force, blend: 0.08f);
    }

    private void AnimateBody(float step, bool moving)
    {
        if (_model == null) return;
        if (_isTrainingDummy)
        {
            // The straw man only rocks on its post when struck.
            float wobble = _hitFlash / 0.12f;
            _model.Rotation = new Vector3(-0.14f * wobble, 0f, Mathf.Sin(_animationTime * 40f) * 0.07f * wobble);
            return;
        }
        _attackAnimationLeft = Mathf.Max(0f, _attackAnimationLeft - step);
        if (_attackAnimationLeft > 0f || _meleeWindup > 0f) return;
        bool walking = moving && !IsStunned();
        bool oneShot = _model.Clip is "Attack" or "Cast" or "Hit";
        if (!walking && oneShot && _model.IsPlaying) return;
        if (!walking)
        {
            _model.Play("Idle", IsStunned() ? 0.3f : 1f);
            return;
        }
        float speed = new Vector2(Velocity.X, Velocity.Z).Length();
        float size = Mathf.Max(0.8f, _bodyBaseY / 0.93f);
        bool running = speed > 2.6f;
        _model.Play(running ? "Run" : "Walk", Mathf.Clamp(speed / ((running ? RunClipSpeed : WalkClipSpeed) * size), 0.6f, 2f));
    }

    private void FlashHit(Color color)
    {
        _model?.Flash(color);
        _hitFlash = 0.12f;
    }
}
