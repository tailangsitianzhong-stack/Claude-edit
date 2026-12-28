package lastblob.film;

import java.util.ArrayList;
import java.util.List;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.PressurePlateBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;

/** Filming only: a village floored with TNT, one pressure plate and one nitwit who keeps almost stepping on it. */
public class Director implements ClientModInitializer {
    private static final int END = 300;
    private static final double SAFE = 0.75; // the plate fires when the villager's centre is closer than 0.7375

    // tick, x, z (blocks from the centre of the plate)
    private static final double[][] WALK = {
        {0, 0.0, 0.77}, {16, 0.0, 0.77}, {44, 1.75, 0.90}, {56, 1.75, 0.90}, {80, 0.80, 0.35}, {102, 0.80, 0.35},
        {116, 0.83, -0.83}, {130, -0.10, -0.83}, {156, -2.05, -0.75}, {190, -2.05, -0.75}, {200, -2.20, 0.05},
        {232, -0.77, 0.0}, {244, -0.77, 0.0}, {262, -0.90, 1.50}, {268, -0.10, 1.75}, {300, 0.0, 0.77},
    };
    // tick, x, z of the person filming
    private static final double[][] CAMERA = {
        {0, 0.20, -2.75}, {50, 0.10, -2.70}, {100, 0.90, -2.85}, {150, 0.30, -3.10}, {190, -0.15, -2.90},
        {240, -0.35, -2.90}, {300, 0.20, -2.75},
    };

    private boolean created;
    private int ready;
    private int t = -1;
    private BlockPos plate;
    private Villager villager;
    private float bodyYaw = 180; // facing the camera, as in the last frame
    private float yaw;
    private float pitch = 20;
    private double walked;
    private Vec3 last;

    @Override
    public void onInitializeClient() {
        ClientTickEvents.END_CLIENT_TICK.register(this::tick);
    }

    private static void log(String what) {
        System.out.println("EVENT " + System.currentTimeMillis() + " " + what);
    }

    private void tick(Minecraft mc) {
        if (!created && mc.screen instanceof TitleScreen) {
            created = true;
            LevelSettings settings = new LevelSettings("film", GameType.SURVIVAL, false, Difficulty.EASY, true,
                new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("film" + System.currentTimeMillis(), settings,
                new WorldOptions(7L, false, false),
                ra -> ra.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value()
                    .createWorldDimensions(),
                mc.screen);
            return;
        }
        var server = mc.getSingleplayerServer();
        if (mc.player == null || server == null || mc.screen != null) {
            return;
        }
        ready++;
        if (ready == 5) {
            server.execute(() -> prepare(player(mc)));
        }
        if (ready == 120) {
            server.execute(() -> village(player(mc)));
        }
        if (ready == 170) {
            server.execute(() -> floor(player(mc)));
        }
        if (ready == 300) {
            server.execute(() -> server.tickRateManager().setTickRate(10)); // filmed at half speed
        }
        if (plate == null) {
            return;
        }
        if (ready >= 320 && t < 0) {
            aim(mc, 0, 1);
        }
        if (ready == 360) {
            t = 0;
            log("START");
        }
        if (t >= 0) {
            int now = t++;
            server.execute(() -> act(player(mc), now));
            aim(mc, Math.min(now, END), 0.16f);
            if (now == END) {
                log("END");
            }
            if (now == END + 10) {
                mc.stop();
            }
        }
    }

    private static ServerPlayer player(Minecraft mc) {
        return mc.getSingleplayerServer().getPlayerList().getPlayers().get(0);
    }

    private void prepare(ServerPlayer player) {
        ServerLevel level = player.serverLevel();
        var server = level.getServer();
        level.setDayTime(9000);
        level.getGameRules().getRule(GameRules.RULE_DAYLIGHT).set(false, server);
        level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false, server);
        level.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false, server);
        level.getGameRules().getRule(GameRules.RULE_RANDOMTICKING).set(0, server);
        level.getGameRules().getRule(GameRules.RULE_ANNOUNCE_ADVANCEMENTS).set(false, server);
        level.setWeatherParameters(1000000, 0, false, false);
    }

    private void village(ServerPlayer player) {
        BlockPos home = player.blockPosition();
        var server = player.serverLevel().getServer();
        server.getCommands().performPrefixedCommand(
            server.createCommandSourceStack().withSuppressedOutput().withLevel(player.serverLevel()),
            "place structure minecraft:village_plains " + home.getX() + " " + home.getY() + " " + (home.getZ() + 14));
    }

    private void floor(ServerPlayer player) {
        ServerLevel level = player.serverLevel();
        BlockPos home = player.blockPosition();
        int tnt = 0;
        int houses = 0;
        for (int dx = -70; dx <= 70; dx++) {
            for (int dz = -50; dz <= 80; dz++) {
                for (int dy = -1; dy <= 0; dy++) {
                    BlockPos p = home.offset(dx, dy, dz);
                    BlockState s = level.getBlockState(p);
                    if (dy == -1 && (s.is(Blocks.GRASS_BLOCK) || s.is(Blocks.DIRT_PATH) || s.is(Blocks.DIRT))) {
                        level.setBlock(p, Blocks.TNT.defaultBlockState(), 2);
                        tnt++;
                    } else if (!s.isAir()) {
                        houses++;
                    }
                }
            }
        }
        plate = openSpot(level, home);
        for (int dx = -5; dx <= 5; dx++) {
            for (int dz = -8; dz <= 3; dz++) {
                level.setBlock(plate.offset(dx, -1, dz), Blocks.TNT.defaultBlockState(), 2);
            }
        }
        level.setBlock(plate, Blocks.STONE_PRESSURE_PLATE.defaultBlockState(), 2);
        List<Entity> others = new ArrayList<>();
        level.getAllEntities().forEach(others::add); // copy first: discarding while iterating breaks the iterator
        others.stream().filter(e -> !(e instanceof ServerPlayer)).forEach(Entity::discard);
        villager = EntityType.VILLAGER.create(level);
        Vec3 at = spot(WALK, 0).add(centre());
        villager.moveTo(at.x, at.y, at.z, bodyYaw, 0);
        villager.finalizeSpawn(level, level.getCurrentDifficultyAt(plate), MobSpawnType.COMMAND, null);
        villager.setVillagerData(villager.getVillagerData().setProfession(VillagerProfession.NITWIT));
        villager.setYBodyRot(bodyYaw);
        villager.setYHeadRot(bodyYaw);
        villager.setNoAi(true);
        level.addFreshEntity(villager);
        var inventory = player.getInventory();
        inventory.clearContent();
        inventory.setItem(1, new ItemStack(Items.BREAD, 5));
        inventory.setItem(2, new ItemStack(Items.FLINT_AND_STEEL));
        inventory.selected = 0;
        System.out.println("BUILT tnt=" + tnt + " other=" + houses);
    }

    /** The free patch nearest to the start, so that no house has to be cut open. */
    private static BlockPos openSpot(ServerLevel level, BlockPos home) {
        BlockPos best = null;
        for (int dx = -24; dx <= 24; dx++) {
            for (int dz = -10; dz <= 30; dz++) {
                BlockPos p = home.offset(dx, 0, dz);
                if ((best == null || p.distManhattan(home) < best.distManhattan(home))
                    && BlockPos.betweenClosedStream(p.offset(-4, 0, -7), p.offset(4, 4, 3))
                        .allMatch(q -> level.getBlockState(q).isAir())) {
                    best = p.immutable();
                }
            }
        }
        System.out.println("PLATE " + best.subtract(home));
        return best;
    }

    private Vec3 centre() {
        return new Vec3(plate.getX() + 0.5, plate.getY(), plate.getZ() + 0.5);
    }

    private static Vec3 spot(double[][] path, int now) {
        for (int i = 1; i < path.length; i++) {
            if (now <= path[i][0]) {
                double u = (now - path[i - 1][0]) / (path[i][0] - path[i - 1][0]);
                return new Vec3(path[i - 1][1] + (path[i][1] - path[i - 1][1]) * u, 0,
                    path[i - 1][2] + (path[i][2] - path[i - 1][2]) * u);
            }
        }
        double[] end = path[path.length - 1];
        return new Vec3(end[1], 0, end[2]);
    }

    private static float towards(Vec3 d) {
        return (float) Math.toDegrees(Math.atan2(-d.x, d.z));
    }

    private static float turn(float from, float to, float limit) {
        float delta = ((to - from) % 360 + 540) % 360 - 180;
        return from + Math.max(-limit, Math.min(limit, delta));
    }

    /** The villager's walk, on the server. */
    private void act(ServerPlayer player, int now) {
        if (now > END) {
            return;
        }
        ServerLevel level = player.serverLevel();
        Vec3 local = spot(WALK, now);
        if (Math.max(Math.abs(local.x), Math.abs(local.z)) < SAFE) {
            log("TOO-CLOSE " + now);
        }
        if (level.getBlockState(plate).getValue(PressurePlateBlock.POWERED)) {
            log("BOOM " + now);
        }
        Vec3 at = local.add(centre());
        Vec3 step = spot(WALK, now + 1).subtract(local);
        boolean moving = step.horizontalDistance() > 0.005;
        float head;
        if (moving) {
            bodyYaw = turn(bodyYaw, towards(step), 22);
            head = bodyYaw + (float) Math.sin(now * 0.11) * 9;
        } else if (now >= 160 && now < 190) { // stops and stares at the person filming
            bodyYaw = turn(bodyYaw, towards(player.position().subtract(at)), 11);
            head = turn(bodyYaw, towards(player.position().subtract(at)), 50);
        } else { // looks around, not at his feet
            bodyYaw = turn(bodyYaw, towards(centre().subtract(at)), 5);
            head = bodyYaw + (float) Math.sin(now * 0.19) * 55;
        }
        float nod = now >= 86 && now < 100 ? 38 : 0; // nearly notices the plate
        villager.moveTo(at.x, at.y, at.z, bodyYaw, nod);
        villager.setYBodyRot(bodyYaw);
        villager.setYHeadRot(head);
        if (last != null) {
            walked += at.distanceTo(last);
            if (walked > 0.55) {
                walked = 0;
                log("STEP " + String.format("%.2f", at.distanceTo(player.position())));
            }
        }
        last = at;
        if (now == 6 || now == 90 || now == 170 || now == 236 || now == 282) {
            log("HMM " + now);
        }
    }

    /** The person filming: walks a little, follows late, never holds the mouse quite still. */
    private void aim(Minecraft mc, int now, float follow) {
        Vec3 stand = spot(CAMERA, now).add(centre());
        Vec3 nitwit = spot(WALK, Math.max(0, now - 3)).add(centre()).add(0, 1.0, 0);
        double share = now >= 160 && now < 190 ? 0.65 : 0.45;
        Vec3 target = centre().add(0, 0.25, 0).lerp(nitwit, share);
        Vec3 d = target.subtract(stand.add(0, mc.player.getEyeHeight(), 0));
        float wantedPitch = (float) -Math.toDegrees(Math.atan2(d.y, d.horizontalDistance()));
        double s = now * 0.05;
        yaw = turn(yaw, towards(d), 360) * follow + yaw * (1 - follow);
        pitch += (wantedPitch - pitch) * follow;
        mc.player.setPos(stand.x, stand.y, stand.z);
        mc.player.setDeltaMovement(Vec3.ZERO);
        mc.player.setYRot(yaw + (float) (Math.sin(s * 5.3) * 0.5 + Math.sin(s * 13.1) * 0.25));
        mc.player.setXRot(pitch + (float) (Math.sin(s * 4.1 + 1) * 0.4 + Math.sin(s * 11.7) * 0.2));
        mc.player.yHeadRot = mc.player.getYRot();
        mc.player.getInventory().selected = 0;
    }
}
