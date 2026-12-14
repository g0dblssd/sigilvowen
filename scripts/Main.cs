using Godot;

namespace Sigilwoven;

public partial class Main : Node3D
{
    public override void _Ready()
    {
        GD.Print("[Sigilwoven] Building world...");

        // Terrain, scenery, lighting, navigation and the raid arena live in scripts/world.
        var world = new WorldRoot();
        AddChild(world);

        var player = new PlayerController();
        AddChild(player);
        player.Position = new Vector3(0, 0.2f, 0);

        var dungeon = new DungeonController();
        AddChild(dungeon);
        dungeon.Setup(player, this);

        var totem = new CrystalTotem();
        AddChild(totem);
        totem.Position = player.Position;

        // Permanent target for verifying casts and damage numbers before combat starts.
        var dummy = new Enemy();
        dummy.Configure(999999f, true);
        AddChild(dummy);
        dummy.Position = new Vector3(0f, 0f, -7f);

        var birth = new SpawnSequence();
        AddChild(birth);
        birth.SurfaceCleared += dungeon.UnlockDungeon;
        dungeon.RaidStateChanged += birth.SetPopulationPaused;
        birth.Setup(player, this);

        var classSelection = new ClassSelectionUI(player);
        classSelection.Confirmed += birth.ConfirmClassChoice;
        AddChild(classSelection);

        var titleScreen = new MainMenuUI();
        titleScreen.Started += classSelection.ShowSelection;
        AddChild(titleScreen);

        var town = new TownHubController();
        AddChild(town);
        town.Setup(player, this);
        world.Bind(player, dungeon, town, dummy);

        GD.Print("[Sigilwoven] World ready.");
    }
}
