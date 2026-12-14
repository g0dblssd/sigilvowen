using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Screen-space health bars and elite names over enemies; also picks the hovered enemy.</summary>
public partial class EnemyBars : Control
{
    private readonly PlayerController _player;
    private readonly Dictionary<ulong, float> _trails = new();
    private float _step;

    public Enemy? Hovered { get; private set; }

    public EnemyBars(PlayerController player)
    {
        _player = player;
        AnchorRight = 1f;
        AnchorBottom = 1f;
        MouseFilter = MouseFilterEnum.Ignore;
    }

    public override void _Process(double delta)
    {
        _step = (float)delta;
        QueueRedraw();
    }

    public override void _Draw()
    {
        Hovered = null;
        Camera3D? camera = GetViewport().GetCamera3D();
        if (camera == null) return;
        Vector2 mouse = GetViewport().GetMousePosition();
        float best = 46f;
        foreach (Node node in GetTree().GetNodesInGroup("enemies"))
        {
            if (node is not Enemy enemy || !IsInstanceValid(enemy) || enemy.IsTrainingDummy || enemy.Health <= 0f) continue;
            Vector3 middle = enemy.GlobalPosition + Vector3.Up * enemy.HeadHeight * 0.5f;
            if (camera.IsPositionBehind(middle)) continue;
            float pointer = camera.UnprojectPosition(middle).DistanceTo(mouse);
            if (pointer < best) { best = pointer; Hovered = enemy; }
        }

        foreach (Node node in GetTree().GetNodesInGroup("enemies"))
        {
            if (node is not Enemy enemy || !IsInstanceValid(enemy) || enemy.IsTrainingDummy || enemy.Health <= 0f) continue;
            // The guardian has its own bar at the top of the screen.
            if (enemy.Archetype == EnemyArchetype.Guardian) continue;
            float fraction = enemy.MaxHp <= 0f ? 0f : Mathf.Clamp(enemy.Health / enemy.MaxHp, 0f, 1f);
            ulong id = enemy.GetInstanceId();
            float trail = _trails.TryGetValue(id, out float previous) ? Mathf.Max(fraction, Mathf.MoveToward(previous, fraction, _step * 0.6f)) : fraction;
            _trails[id] = trail;

            bool hovered = enemy == Hovered;
            bool near = enemy.GlobalPosition.DistanceTo(_player.GlobalPosition) < 24f;
            if (!near || (!enemy.IsElite && !hovered && fraction >= 0.999f)) continue;
            Vector3 head = enemy.GlobalPosition + Vector3.Up * (enemy.HeadHeight + 0.35f);
            if (camera.IsPositionBehind(head)) continue;
            Vector2 at = camera.UnprojectPosition(head).Round();
            float width = enemy.IsElite ? 92f : 54f;
            float height = enemy.IsElite ? 8f : 5f;
            var rect = new Rect2(at.X - width * 0.5f, at.Y - height, width, height);
            DrawRect(rect.Grow(1.5f), new Color(0f, 0f, 0f, 0.85f));
            DrawRect(new Rect2(rect.Position, new Vector2(width * trail, height)), new Color(0.98f, 0.85f, 0.6f));
            DrawRect(new Rect2(rect.Position, new Vector2(width * fraction, height)), enemy.IsElite ? new Color(0.88f, 0.42f, 0.08f) : new Color(0.78f, 0.11f, 0.09f));
            DrawRect(new Rect2(rect.Position, new Vector2(width * fraction, height * 0.4f)), new Color(1f, 1f, 1f, 0.18f));
            if (enemy.IsElite || hovered)
            {
                if (enemy.IsElite) DrawRect(rect.Grow(2.5f), UiTheme.Gold, false, 1f);
                UiOrnaments.Text(this, UiTheme.Bold, new Vector2(at.X - 160f, rect.Position.Y - 6f), enemy.DisplayTitle, 13,
                    enemy.IsElite ? UiTheme.Gold : UiTheme.Text, 320f, HorizontalAlignment.Center);
            }
        }
        if (_trails.Count > 400) _trails.Clear();
    }
}
