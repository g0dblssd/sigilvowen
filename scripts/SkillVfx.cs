using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>
/// Code-built spell effects: particles, ground decals, ribbons and short-lived lights.
/// Linked effects add a second visible element. All meshes and materials are cached.
/// </summary>
public static class SkillVfx
{
    private const int MaxFlashLights = 10;
    private static int _flashLights;

    private static readonly Dictionary<string, ParticleProcessMaterial> Processes = new();
    private static readonly Dictionary<string, ShaderMaterial> Shaders = new();
    private static readonly Dictionary<DamageElement, ShaderMaterial> Sigils = new();
    private static readonly Dictionary<Color, StandardMaterial3D> Solids = new();
    private static PlaneMesh? _unitQuad;

    private static PlaneMesh UnitQuad => _unitQuad ??= new PlaneMesh { Size = Vector2.One * 2f };

    public static Color ElementColor(DamageElement element)
    {
        return element switch
        {
            DamageElement.Fire => new Color(0.92f, 0.3f, 0.05f),
            DamageElement.Cold => new Color(0.5f, 0.68f, 0.78f),
            DamageElement.Lightning => new Color(0.66f, 0.7f, 0.86f),
            DamageElement.Poison => new Color(0.4f, 0.52f, 0.14f),
            _ => new Color(0.72f, 0.62f, 0.48f),
        };
    }

    public static void SpawnCastRing(Node scene, Vector3 position, DamageElement element, float size)
    {
        if (!Sigils.TryGetValue(element, out ShaderMaterial? sigil))
            Sigils[element] = sigil = WorldMaterials.Sigil(ElementColor(element), 1.8f, 0.1f, 18f, 4f);
        var disc = new MeshInstance3D { Mesh = UnitQuad, MaterialOverride = sigil, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off };
        scene.AddChild(disc);
        disc.GlobalPosition = Ground(position, 0.07f);
        disc.Scale = Vector3.One * 0.3f * size;
        disc.SetInstanceShaderParameter("fade", 1f);
        Tween tween = disc.CreateTween();
        tween.SetParallel(true);
        tween.TweenProperty(disc, "scale", Vector3.One * 1.25f * size, 0.34f).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
        tween.TweenProperty(disc, "instance_shader_parameters/fade", 0f, 0.34f).SetTrans(Tween.TransitionType.Expo).SetEase(Tween.EaseType.In);
        tween.Chain().TweenCallback(Callable.From(disc.QueueFree));
        Burst(scene, position + Vector3.Up * 0.2f, element, "rise", Mathf.RoundToInt(7 * size));
    }

    public static void SpawnImpact(Node scene, Vector3 position, DamageElement element, bool linked)
    {
        Color colour = ElementColor(element);
        Flash(scene, position + Vector3.Up * 0.9f, colour, 3.6f, 6.5f, 0.32f);
        Wave(scene, position, colour, linked ? 2.6f : 1.9f, 0.3f);
        Burst(scene, position + Vector3.Up * 0.2f, element, "core", 10);
        Burst(scene, position + Vector3.Up * 0.3f, element, "spark", linked ? 26 : 16);
        if (element == DamageElement.Fire)
        {
            Burst(scene, position + Vector3.Up * 0.5f, element, "smoke", 6);
            Scorch(scene, position, new Color(0.01f, 0.006f, 0.005f, 0.75f), 1.4f, 3f, 0.5f);
        }
        else if (element == DamageElement.Cold) Spikes(scene, position, 6, 0.9f, 0.7f);
        if (linked) SpawnLightningArcs(scene, position, 5);
    }

    public static void SpawnSkillImpact(Node scene, SkillData skill, Vector3 position, ResolvedCast resolved)
    {
        switch (skill.Id)
        {
            case "meteor":
                SpawnMeteor(scene, position, resolved.Element);
                break;
            case "ice_nova":
                SpawnNova(scene, position, DamageElement.Cold, 22);
                break;
            case "firestorm":
                SpawnStorm(scene, position, DamageElement.Fire);
                break;
            case "thunderstorm":
                SpawnStorm(scene, position, DamageElement.Lightning);
                break;
            case "earthquake":
                SpawnEarthquake(scene, position);
                break;
            case "plague_nova":
            case "toxic_cloud":
                SpawnCloud(scene, position, DamageElement.Poison, 26);
                break;
            default:
                SpawnImpact(scene, position, resolved.Element, resolved.AppliedLinks.Count > 0);
                break;
        }
        SpawnLinkLayers(scene, position, resolved);
    }

    public static void SpawnProjectileImpact(Node scene, string skillId, Vector3 position, ResolvedCast resolved)
    {
        if (skillId == "frostbolt")
        {
            SpawnNova(scene, position, DamageElement.Cold, 9);
        }
        else if (skillId is "chain_lightning" or "arc_surge" or "spark_bolt")
        {
            SpawnLightningArcs(scene, position, skillId == "arc_surge" ? 8 : 5);
            Burst(scene, position, DamageElement.Lightning, "spark", 14);
        }
        else if (skillId == "venom_fang")
        {
            SpawnCloud(scene, position, DamageElement.Poison, 9);
        }
        else
        {
            SpawnImpact(scene, position, resolved.Element, false);
        }
        SpawnLinkLayers(scene, position, resolved);
    }

    public static void SpawnProjectileTrail(Node scene, Vector3 position, DamageElement element, bool linked)
    {
        Burst(scene, position, element, "trail", linked ? 3 : 2);
    }

    public static void SpawnBeam(Node scene, Vector3 from, Vector3 to, DamageElement element, float width = 0.08f)
    {
        if (from.DistanceSquaredTo(to) < 0.01f) return;
        float jag = element == DamageElement.Lightning ? 0.45f : 0.04f;
        Ribbon(scene, from, to, ElementColor(element), width * 3.2f, jag, 0.2f);
        if (element == DamageElement.Lightning) Ribbon(scene, from, to, ElementColor(element), width * 1.4f, 0.8f, 0.14f);
        Burst(scene, to, element, "spark", 8);
    }

    public static void SpawnLinkLayers(Node scene, Vector3 position, ResolvedCast resolved)
    {
        foreach (string linkId in resolved.AppliedLinks)
        {
            switch (linkId)
            {
                case "lightning_form":
                case "lightning_imbuement":
                    SpawnLightningArcs(scene, position, 4);
                    break;
                case "fire_link":
                    Wave(scene, position, ElementColor(DamageElement.Fire), 2.2f, 0.36f);
                    Burst(scene, position + Vector3.Up * 0.2f, DamageElement.Fire, "core", 8);
                    break;
                case "cold_touch":
                    SpawnNova(scene, position, DamageElement.Cold, 6);
                    break;
                case "venom_seal":
                    SpawnCloud(scene, position, DamageElement.Poison, 6);
                    break;
                case "execution_mark":
                    SpawnCastRing(scene, position, DamageElement.Physical, 0.9f);
                    break;
                case "chain_extension":
                    SpawnCastRing(scene, position, DamageElement.Lightning, 1.7f);
                    break;
                case "stun_impacts":
                    Wave(scene, position, new Color(0.7f, 0.55f, 0.3f), 3.4f, 0.34f);
                    break;
                case "persist_aura":
                    SpawnCastRing(scene, position, resolved.Element, 2.1f);
                    break;
                case "aether_pulse_link":
                    SpawnCastRing(scene, position, DamageElement.Lightning, 0.9f);
                    SpawnCastRing(scene, position, DamageElement.Cold, 1.25f);
                    break;
            }
        }
    }

    public static void SpawnSummon(Node scene, Vector3 position, DamageElement element, bool linked)
    {
        SpawnCastRing(scene, position, element, 1.7f);
        Ribbon(scene, position + Vector3.Up * 7f, position, ElementColor(element), 0.9f, 0.05f, 0.45f);
        Burst(scene, position + Vector3.Up * 0.2f, element, "rise", 24);
        Flash(scene, position + Vector3.Up, ElementColor(element), 3f, 6f, 0.5f);
        if (linked) SpawnLightningArcs(scene, position, 4);
    }

    public static void SpawnDashTrail(Node scene, Vector3 from, Vector3 to, DamageElement element, bool lightningLinked)
    {
        Color colour = ElementColor(element);
        float distance = from.DistanceTo(to);
        if (distance > 0.3f)
        {
            Ribbon(scene, from + Vector3.Up * 0.7f, to + Vector3.Up * 0.7f, colour, 0.75f, 0.03f, 0.28f);
            int marks = Mathf.Clamp(Mathf.CeilToInt(distance / 0.8f), 2, 9);
            for (int i = 0; i <= marks; i++)
                Burst(scene, from.Lerp(to, i / (float)marks) + Vector3.Up * 0.25f, element, element == DamageElement.Physical ? "dust" : "core", 3);
        }
        SpawnImpact(scene, to, element, lightningLinked);
        if (lightningLinked) SpawnLightningArcs(scene, to, 6);
    }

    public static void SpawnLightningArcs(Node scene, Vector3 position, int count)
    {
        Color colour = ElementColor(DamageElement.Lightning);
        for (int i = 0; i < count; i++)
        {
            float angle = Mathf.Tau * i / count + GD.Randf();
            var end = position + new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * (1f + GD.Randf() * 0.8f);
            end.Y = 0.1f;
            Ribbon(scene, position + Vector3.Up * (0.8f + GD.Randf() * 0.6f), end, colour, 0.16f, 0.35f, 0.2f);
        }
        Flash(scene, position + Vector3.Up, colour, 2.4f, 5f, 0.2f);
    }

    public static void SpawnMeleeHit(Node scene, Vector3 position)
    {
        var slash = new MeshInstance3D { Mesh = UnitQuad, MaterialOverride = Effect("fx_slash"), CastShadow = GeometryInstance3D.ShadowCastingSetting.Off };
        scene.AddChild(slash);
        slash.GlobalPosition = position;
        slash.Rotation = new Vector3((float)GD.RandRange(-0.35, 0.35), GD.Randf() * Mathf.Tau, (float)GD.RandRange(-0.35, 0.35));
        slash.Scale = Vector3.One * 1.25f;
        slash.SetInstanceShaderParameter("tint", ElementColor(DamageElement.Physical));
        slash.SetInstanceShaderParameter("sweep", 0.05f);
        Tween tween = slash.CreateTween();
        tween.TweenProperty(slash, "instance_shader_parameters/sweep", 1f, 0.22f);
        tween.TweenCallback(Callable.From(slash.QueueFree));
        Burst(scene, position, DamageElement.Physical, "spark", 5);
        SpawnBlood(scene, position);
    }

    /// <summary>Spray of dark droplets, a brief red mist and a stain that soaks into the ground.</summary>
    private static void SpawnBlood(Node scene, Vector3 position)
    {
        Burst(scene, position, DamageElement.Physical, "blood", 16);
        Burst(scene, position, DamageElement.Physical, "gore", 4);
        var offset = new Vector3((float)GD.RandRange(-0.5, 0.5), 0f, (float)GD.RandRange(-0.5, 0.5));
        Scorch(scene, position + offset, new Color(0.075f, 0.004f, 0.003f, 0.85f), 0.5f + GD.Randf() * 0.4f, 7f, 0f);
    }

    /// <summary>A flat expanding ring; also used by the telegraphed hazards when they go off.</summary>
    public static void Wave(Node scene, Vector3 position, Color colour, float radius, float duration)
    {
        var wave = new MeshInstance3D { Mesh = UnitQuad, MaterialOverride = Effect("fx_wave"), CastShadow = GeometryInstance3D.ShadowCastingSetting.Off };
        scene.AddChild(wave);
        wave.GlobalPosition = Ground(position, 0.1f);
        wave.Scale = Vector3.One * radius * 0.15f;
        wave.SetInstanceShaderParameter("tint", colour);
        wave.SetInstanceShaderParameter("fade", 1f);
        wave.SetInstanceShaderParameter("energy", 1.8f);
        Tween tween = wave.CreateTween();
        tween.SetParallel(true);
        tween.TweenProperty(wave, "scale", Vector3.One * radius, duration).SetTrans(Tween.TransitionType.Cubic).SetEase(Tween.EaseType.Out);
        tween.TweenProperty(wave, "instance_shader_parameters/fade", 0f, duration).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
        tween.Chain().TweenCallback(Callable.From(wave.QueueFree));
    }

    private static void Scorch(Node scene, Vector3 position, Color colour, float radius, float duration, float glow)
    {
        var mark = new MeshInstance3D { Mesh = UnitQuad, MaterialOverride = Effect("fx_scorch"), CastShadow = GeometryInstance3D.ShadowCastingSetting.Off };
        scene.AddChild(mark);
        mark.GlobalPosition = Ground(position, 0.055f + GD.Randf() * 0.01f);
        mark.Scale = Vector3.One * radius;
        mark.RotationDegrees = new Vector3(0f, GD.Randf() * 360f, 0f);
        mark.SetInstanceShaderParameter("tint", colour);
        mark.SetInstanceShaderParameter("fade", 1f);
        mark.SetInstanceShaderParameter("glow", glow);
        Tween tween = mark.CreateTween();
        tween.TweenProperty(mark, "instance_shader_parameters/glow", 0f, duration * 0.5f);
        tween.TweenProperty(mark, "instance_shader_parameters/fade", 0f, duration * 0.5f);
        tween.TweenCallback(Callable.From(mark.QueueFree));
    }

    private static void SpawnMeteor(Node scene, Vector3 position, DamageElement element)
    {
        Color colour = ElementColor(element);
        SpawnCastRing(scene, position, element, 2.6f);
        var meteor = new Node3D();
        scene.AddChild(meteor);
        meteor.GlobalPosition = position + new Vector3(2.4f, 9f, 1.2f);
        meteor.AddChild(new MeshInstance3D { Mesh = PropLibrary.Get("rock_3"), Scale = Vector3.One * 1.3f, MaterialOverride = Solid(colour.Darkened(0.45f)) });
        meteor.AddChild(new OmniLight3D { LightColor = colour, LightEnergy = 4f, OmniRange = 8f });
        GpuParticles3D trail = VfxKit.Particles(Process(element, "meteor"), VfxKit.Quad(0.9f, VfxKit.Puff, additive: true), 40, 0.45f);
        trail.Preprocess = 0f;
        meteor.AddChild(trail);
        Tween fall = meteor.CreateTween();
        fall.TweenProperty(meteor, "global_position", position + new Vector3(0f, 0.3f, 0f), 0.24f)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
        fall.TweenCallback(Callable.From(() =>
        {
            SpawnImpact(scene, position, element, false);
            Wave(scene, position, colour, 4f, 0.45f);
            Burst(scene, position + Vector3.Up * 0.3f, element, "debris", 14);
            Burst(scene, position + Vector3.Up * 0.6f, element, "smoke", 12);
            Scorch(scene, position, new Color(0.012f, 0.006f, 0.004f, 0.9f), 2.6f, 4.5f, 1f);
            Flash(scene, position + Vector3.Up * 1.6f, colour, 7f, 11f, 0.5f);
            meteor.QueueFree();
        }));
    }

    private static void SpawnNova(Node scene, Vector3 position, DamageElement element, int count)
    {
        float radius = count > 12 ? 3.6f : 2f;
        Color colour = ElementColor(element);
        Wave(scene, position, colour, radius * 1.15f, 0.4f);
        Flash(scene, position + Vector3.Up, colour, 3f, radius * 2.4f, 0.4f);
        Burst(scene, position + Vector3.Up * 0.3f, element, "core", count);
        Burst(scene, position + Vector3.Up * 0.3f, element, "spark", count);
        Spikes(scene, position, count, radius, count > 12 ? 1.15f : 0.75f);
        Scorch(scene, position, new Color(0.62f, 0.82f, 0.95f, 0.5f), radius, 2.2f, 0f);
    }

    /// <summary>Ice crystals that erupt outward and melt away.</summary>
    private static void Spikes(Node scene, Vector3 position, int count, float radius, float height)
    {
        var root = new Node3D();
        scene.AddChild(root);
        root.GlobalPosition = Ground(position, 0f);
        StandardMaterial3D ice = Solid(new Color(0.3f, 0.4f, 0.48f));
        for (int i = 0; i < count; i++)
        {
            float angle = Mathf.Tau * i / count + GD.Randf() * 0.3f;
            var outward = new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle));
            var spike = new MeshInstance3D
            {
                Mesh = new CylinderMesh { TopRadius = 0f, BottomRadius = 0.13f, Height = height * (0.7f + GD.Randf() * 0.7f), RadialSegments = 5, Rings = 0 },
                MaterialOverride = ice,
                Position = outward * radius * 0.2f,
                Scale = Vector3.One * 0.05f,
                CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
            };
            spike.Rotation = new Vector3(outward.Z * 0.55f, 0f, -outward.X * 0.55f);
            root.AddChild(spike);
            Vector3 target = outward * radius * (0.6f + GD.Randf() * 0.4f) + Vector3.Up * 0.25f;
            Tween tween = spike.CreateTween();
            tween.SetParallel(true);
            tween.TweenProperty(spike, "position", target, 0.22f).SetTrans(Tween.TransitionType.Cubic).SetEase(Tween.EaseType.Out);
            tween.TweenProperty(spike, "scale", Vector3.One, 0.16f).SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
            tween.Chain().TweenInterval(0.25f);
            tween.Chain().TweenProperty(spike, "scale", new Vector3(0.6f, 0.02f, 0.6f), 0.25f);
        }
        Expire(root, 0.8f);
    }

    private static void SpawnStorm(Node scene, Vector3 position, DamageElement element)
    {
        Color colour = ElementColor(element);
        SpawnCastRing(scene, position, element, 3.4f);
        var cloud = new Node3D();
        scene.AddChild(cloud);
        for (int i = 0; i < 8; i++)
        {
            float angle = GD.Randf() * Mathf.Tau;
            float radius = Mathf.Sqrt(GD.Randf()) * 3.2f;
            Vector3 strike = Ground(position, 0f) + new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * radius;
            var sky = strike + new Vector3((float)GD.RandRange(-1.2, 1.2), 7f + GD.Randf() * 3f, (float)GD.RandRange(-1.2, 1.2));
            Tween delay = cloud.CreateTween();
            delay.TweenInterval(i * 0.045);
            delay.TweenCallback(Callable.From(() =>
            {
                if (element == DamageElement.Lightning)
                {
                    Ribbon(scene, sky, strike, colour, 0.5f, 0.7f, 0.24f);
                    Ribbon(scene, sky, strike, colour, 0.18f, 1.3f, 0.18f);
                    Flash(scene, strike + Vector3.Up, colour, 4f, 6f, 0.22f);
                }
                else
                {
                    Ribbon(scene, sky, strike, colour, 0.55f, 0.06f, 0.2f);
                    Burst(scene, strike + Vector3.Up * 0.2f, element, "core", 6);
                    Scorch(scene, strike, new Color(0.012f, 0.006f, 0.004f, 0.75f), 0.8f, 2.5f, 0.8f);
                    Flash(scene, strike + Vector3.Up, colour, 3f, 5f, 0.3f);
                }
                Wave(scene, strike, colour, 1.2f, 0.25f);
                Burst(scene, strike + Vector3.Up * 0.15f, element, "spark", 10);
            }));
        }
        Expire(cloud, 0.6f);
    }

    private static void SpawnEarthquake(Node scene, Vector3 position)
    {
        var dust = new Color(0.5f, 0.38f, 0.26f);
        Wave(scene, position, dust, 4.6f, 0.45f);
        Flash(scene, position + Vector3.Up, dust, 2f, 7f, 0.35f);
        Scorch(scene, position, new Color(0.02f, 0.014f, 0.01f, 0.85f), 3.6f, 3.5f, 0.55f);
        Burst(scene, position + Vector3.Up * 0.3f, DamageElement.Physical, "dust", 26);
        Burst(scene, position + Vector3.Up * 0.2f, DamageElement.Physical, "debris", 22);
        var root = new Node3D();
        scene.AddChild(root);
        root.GlobalPosition = Ground(position, 0f);
        for (int i = 0; i < 12; i++)
        {
            float angle = Mathf.Tau * i / 12f + GD.Randf() * 0.25f;
            float reach = 1.3f + GD.Randf() * 1.8f;
            var slab = new MeshInstance3D
            {
                Mesh = PropLibrary.Get("rock_3"),
                Position = new Vector3(Mathf.Cos(angle) * reach, -0.5f, Mathf.Sin(angle) * reach),
                Rotation = new Vector3((float)GD.RandRange(-0.5, 0.5), GD.Randf() * Mathf.Tau, (float)GD.RandRange(-0.5, 0.5)),
                Scale = Vector3.One * (0.6f + GD.Randf() * 0.7f),
            };
            root.AddChild(slab);
            Tween tween = slab.CreateTween();
            tween.TweenProperty(slab, "position:y", 0.12f, 0.1f).SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
            tween.TweenInterval(0.35f);
            tween.TweenProperty(slab, "position:y", -0.8f, 0.3f);
        }
        Expire(root, 0.8f);
    }

    private static void SpawnCloud(Node scene, Vector3 position, DamageElement element, int count)
    {
        float scale = count > 12 ? 1f : 0.5f;
        Burst(scene, position + Vector3.Up * 0.4f, element, "cloud", count);
        Burst(scene, position + Vector3.Up * 0.2f, element, "rise", count / 2);
        Scorch(scene, position, new Color(0.07f, 0.11f, 0.02f, 0.75f), 2.6f * scale, 2.6f, 0.25f);
        Flash(scene, position + Vector3.Up, ElementColor(element), 1.8f * scale + 0.6f, 5f, 0.6f);
    }

    // ------------------------------------------------------------ building blocks
    private static Vector3 Ground(Vector3 position, float height) => new(position.X, height, position.Z);

    private static ShaderMaterial Effect(string name)
    {
        if (!Shaders.TryGetValue(name, out ShaderMaterial? material))
        {
            Shaders[name] = material = new ShaderMaterial { Shader = WorldMaterials.Shader(name) };
            if (name is "fx_wave" or "fx_scorch") material.SetShaderParameter("noise_tex", WorldMaterials.Noise);
        }
        return material;
    }

    private static StandardMaterial3D Solid(Color colour)
    {
        if (!Solids.TryGetValue(colour, out StandardMaterial3D? material))
            Solids[colour] = material = new StandardMaterial3D
            {
                AlbedoColor = colour,
                Roughness = 0.12f,
                Metallic = 0.45f,
                EmissionEnabled = true,
                Emission = colour,
                EmissionEnergyMultiplier = 0.25f,
            };
        return material;
    }

    private static void Expire(Node node, float seconds)
    {
        Tween tween = node.CreateTween();
        tween.TweenInterval(seconds);
        tween.TweenCallback(Callable.From(node.QueueFree));
    }

    private static void Flash(Node scene, Vector3 position, Color colour, float energy, float range, float duration)
    {
        if (_flashLights >= MaxFlashLights) return;
        _flashLights++;
        var light = new OmniLight3D { LightColor = colour, LightEnergy = energy, OmniRange = range };
        light.TreeExited += () => _flashLights--;
        scene.AddChild(light);
        light.GlobalPosition = position;
        Tween tween = light.CreateTween();
        tween.TweenProperty(light, "light_energy", 0f, duration).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
        tween.TweenCallback(Callable.From(light.QueueFree));
    }

    /// <summary>A camera-facing strip between two points, optionally jagged like lightning.</summary>
    private static void Ribbon(Node scene, Vector3 from, Vector3 to, Color colour, float width, float jag, float duration)
    {
        Vector3 delta = to - from;
        float length = delta.Length();
        if (length < 0.05f) return;
        Camera3D? camera = scene.GetViewport()?.GetCamera3D();
        Vector3 view = camera != null ? (camera.GlobalPosition - (from + to) * 0.5f).Normalized() : Vector3.Up;
        Vector3 side = delta.Cross(view).Normalized();
        Vector3 up = delta.Normalized().Cross(side);
        int segments = jag > 0.1f ? Mathf.Clamp(Mathf.CeilToInt(length / 0.55f), 3, 16) : 8;
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.TriangleStrip);
        for (int i = 0; i <= segments; i++)
        {
            float t = i / (float)segments;
            Vector3 point = delta * t;
            float taper = Mathf.Sin(Mathf.Pi * Mathf.Lerp(0.08f, 0.92f, t));
            if (i > 0 && i < segments) point += (side * (float)GD.RandRange(-jag, jag) + up * (float)GD.RandRange(-jag, jag) * 0.6f) * 0.6f;
            st.SetUV(new Vector2(0f, t));
            st.AddVertex(point - side * width * 0.5f * taper);
            st.SetUV(new Vector2(1f, t));
            st.AddVertex(point + side * width * 0.5f * taper);
        }
        var ribbon = new MeshInstance3D { Mesh = st.Commit(), MaterialOverride = Effect("fx_beam"), CastShadow = GeometryInstance3D.ShadowCastingSetting.Off };
        scene.AddChild(ribbon);
        ribbon.GlobalPosition = from;
        ribbon.SetInstanceShaderParameter("tint", colour);
        ribbon.SetInstanceShaderParameter("fade", 1f);
        Tween tween = ribbon.CreateTween();
        tween.TweenProperty(ribbon, "instance_shader_parameters/fade", 0f, duration).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
        tween.TweenCallback(Callable.From(ribbon.QueueFree));
    }

    private static void Burst(Node scene, Vector3 position, DamageElement element, string kind, int amount)
    {
        amount = Mathf.Max(1, Mathf.RoundToInt(amount * WorldSettings.ParticleScale));
        var (size, texture, additive, energy, lifetime) = kind switch
        {
            "spark" => (0.16f, VfxKit.Spark, true, 2.6f, 0.45f),
            "core" => (0.7f, VfxKit.Puff, true, 0.8f, 0.38f),
            "blood" => (0.13f, VfxKit.Dot, false, 1f, 0.55f),
            "gore" => (0.55f, VfxKit.Puff, false, 1f, 0.45f),
            "smoke" => (1.2f, VfxKit.Puff, false, 1f, 1.3f),
            "dust" => (1.1f, VfxKit.Puff, false, 1f, 0.9f),
            "debris" => (0.16f, VfxKit.Dot, false, 1f, 0.8f),
            "cloud" => (1.3f, VfxKit.Puff, false, 1f, 1.5f),
            "rise" => (0.14f, VfxKit.Dot, true, 2.4f, 0.9f),
            _ => (0.26f, VfxKit.Dot, true, 1.8f, 0.28f),
        };
        GpuParticles3D particles = VfxKit.Particles(Process(element, kind), VfxKit.Quad(size, texture, additive, energy), amount, lifetime);
        particles.OneShot = true;
        particles.Preprocess = 0f;
        particles.Explosiveness = kind is "rise" ? 0.5f : 0.95f;
        scene.AddChild(particles);
        particles.GlobalPosition = position;
        particles.Emitting = true;
        Expire(particles, lifetime + 0.2f);
    }

    private static ParticleProcessMaterial Process(DamageElement element, string kind)
    {
        string key = $"{element}:{kind}";
        if (Processes.TryGetValue(key, out ParticleProcessMaterial? cached)) return cached;
        Color c = ElementColor(element);
        var clear = new Color(c, 0f);
        var p = new ParticleProcessMaterial
        {
            EmissionShape = ParticleProcessMaterial.EmissionShapeEnum.Sphere,
            EmissionSphereRadius = 0.2f,
            Direction = Vector3.Up,
            Spread = 180f,
            ScaleMin = 0.6f,
            ScaleMax = 1.3f,
            ColorRamp = VfxKit.Ramp(new Color(0.95f, 0.86f, 0.72f), c, new Color(c.R * 0.6f, c.G * 0.4f, c.B * 0.5f, 0f)),
        };
        switch (kind)
        {
            case "spark":
                p.InitialVelocityMin = 3f; p.InitialVelocityMax = 8f;
                p.Gravity = new Vector3(0f, element == DamageElement.Cold ? -5f : -11f, 0f);
                p.DampingMin = 2f; p.DampingMax = 4f;
                p.ScaleCurve = VfxKit.Curve(1f, 0.8f, 0f);
                break;
            case "core":
                p.InitialVelocityMin = 0.6f; p.InitialVelocityMax = 3f;
                p.Gravity = new Vector3(0f, element == DamageElement.Fire ? 3f : 0f, 0f);
                p.DampingMin = 4f; p.DampingMax = 7f;
                p.ScaleCurve = VfxKit.Curve(0.4f, 1f, 0.2f);
                break;
            case "smoke":
                p.InitialVelocityMin = 0.4f; p.InitialVelocityMax = 1.6f;
                p.Gravity = new Vector3(0.2f, 1.1f, 0f);
                p.DampingMin = 1f; p.DampingMax = 2f;
                p.ScaleCurve = VfxKit.Curve(0.5f, 1f, 1.6f);
                p.ColorRamp = VfxKit.Ramp(new Color(0.12f, 0.08f, 0.07f, 0.55f), new Color(0.08f, 0.07f, 0.08f, 0.35f), new Color(0.05f, 0.05f, 0.06f, 0f));
                break;
            case "dust":
                p.InitialVelocityMin = 1.5f; p.InitialVelocityMax = 4.5f;
                p.Spread = 90f; p.Flatness = 0.85f; p.Direction = Vector3.Right;
                p.Gravity = new Vector3(0f, 0.5f, 0f);
                p.DampingMin = 4f; p.DampingMax = 6f;
                p.ScaleCurve = VfxKit.Curve(0.4f, 1f, 1.4f);
                p.ColorRamp = VfxKit.Ramp(new Color(0.42f, 0.34f, 0.25f, 0.6f), new Color(0.3f, 0.25f, 0.2f, 0.35f), new Color(0.2f, 0.17f, 0.15f, 0f));
                break;
            case "debris":
                p.InitialVelocityMin = 3f; p.InitialVelocityMax = 7f;
                p.Spread = 55f;
                p.Gravity = new Vector3(0f, -16f, 0f);
                p.ColorRamp = VfxKit.Ramp(new Color(0.2f, 0.16f, 0.13f), new Color(0.14f, 0.12f, 0.1f), new Color(0.1f, 0.09f, 0.08f, 0f));
                break;
            case "cloud":
                p.EmissionSphereRadius = 1.3f;
                p.InitialVelocityMin = 0.2f; p.InitialVelocityMax = 1.1f;
                p.Spread = 90f; p.Flatness = 0.7f; p.Direction = Vector3.Right;
                p.Gravity = new Vector3(0f, 0.35f, 0f);
                p.ScaleCurve = VfxKit.Curve(0.5f, 1f, 1.3f);
                p.ColorRamp = VfxKit.Ramp(new Color(c, 0f), new Color(c.R * 0.8f, c.G * 0.8f, c.B * 0.8f, 0.42f), new Color(c.R * 0.3f, c.G * 0.45f, c.B * 0.2f, 0.28f), clear);
                break;
            case "rise":
                p.EmissionSphereRadius = 0.9f;
                p.InitialVelocityMin = 0.8f; p.InitialVelocityMax = 2.6f;
                p.Spread = 10f;
                break;
            case "blood":
                p.InitialVelocityMin = 2f; p.InitialVelocityMax = 5.5f;
                p.Spread = 75f;
                p.Gravity = new Vector3(0f, -15f, 0f);
                p.ColorRamp = VfxKit.Ramp(new Color(0.24f, 0.008f, 0.005f), new Color(0.15f, 0.004f, 0.003f), new Color(0.08f, 0f, 0f, 0f));
                break;
            case "gore":
                p.InitialVelocityMin = 0.5f; p.InitialVelocityMax = 2f;
                p.Gravity = new Vector3(0f, -2f, 0f);
                p.ScaleCurve = VfxKit.Curve(0.4f, 1f, 1.3f);
                p.ColorRamp = VfxKit.Ramp(new Color(0.2f, 0.006f, 0.004f, 0.7f), new Color(0.11f, 0.003f, 0.002f, 0.4f), new Color(0.05f, 0f, 0f, 0f));
                break;
            case "meteor":
                p.EmissionSphereRadius = 0.35f;
                p.InitialVelocityMin = 0.2f; p.InitialVelocityMax = 1f;
                p.Gravity = new Vector3(0f, 1f, 0f);
                p.ScaleCurve = VfxKit.Curve(1f, 0.8f, 0.2f);
                break;
            default: // trail
                p.EmissionSphereRadius = 0.08f;
                p.InitialVelocityMin = 0.1f; p.InitialVelocityMax = 0.6f;
                p.Gravity = new Vector3(0f, 0f, 0f);
                p.ScaleCurve = VfxKit.Curve(1f, 0.6f, 0f);
                break;
        }
        return Processes[key] = p;
    }

    /// <summary>Continuous particle tail for a moving projectile.</summary>
    public static GpuParticles3D Trail(DamageElement element)
    {
        GpuParticles3D trail = VfxKit.Particles(Process(element, "trail"), VfxKit.Quad(0.42f, VfxKit.Puff, additive: true), Mathf.RoundToInt(28 * WorldSettings.ParticleScale), 0.3f);
        trail.Preprocess = 0f;
        return trail;
    }
}
