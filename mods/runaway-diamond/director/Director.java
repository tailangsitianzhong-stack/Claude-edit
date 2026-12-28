package lastblob.runaway;

import java.util.HashMap;
import java.util.Map;
import java.util.Random;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.event.player.AttackBlockCallback;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;

/** Filming only: builds a set, plays the story and moves the camera. Not part of the released mod. */
public class Director implements ClientModInitializer {
    private static final int END = 420;
    private boolean created;
    private int ready;
    private int t = -1;
    private int yeetAt = -1;
    private BlockPos orePos;
    private Vec3 cam;
    private float yaw;
    private float pitch = 15;
    private boolean landed;
    private final Map<Integer, String> lines = new HashMap<>();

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
            LevelSettings settings = new LevelSettings("film", GameType.CREATIVE, false, Difficulty.EASY, true,
                new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("film" + System.currentTimeMillis(), settings,
                new WorldOptions(1L, false, false),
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
        if (ready == 10) {
            server.execute(() -> build(server.getPlayerList().getPlayers().get(0)));
        }
        if (ready == 120) {
            server.execute(() -> server.tickRateManager().setTickRate(10)); // filmed at half speed
        }
        if (ready < 20) {
            return;
        }
        if (ready == 150) {
            t = 0;
            log("START");
        }
        if (t >= 0) {
            int now = t++;
            server.execute(() -> act(server.getPlayerList().getPlayers().get(0), now));
            film(mc, now);
            if (now == END) {
                log("END");
            }
            if (now == END + 10) {
                mc.stop();
            }
        } else if (orePos != null) {
            look(mc, new Vec3(orePos.getX() + 0.5, orePos.getY(), orePos.getZ() - 5.5),
                Vec3.atCenterOf(orePos), 1);
        }
    }

    private void build(ServerPlayer player) {
        ServerLevel level = player.serverLevel();
        level.setDayTime(5000);
        level.getGameRules().getRule(GameRules.RULE_DAYLIGHT).set(false, level.getServer());
        level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false, level.getServer());
        level.setWeatherParameters(1000000, 0, false, false);
        player.setGameMode(GameType.SPECTATOR); // no hand or hotbar in the picture
        BlockPos home = player.blockPosition();
        orePos = home.offset(0, 0, 5);
        Random random = new Random(4);
        Block[] flowers = {Blocks.POPPY, Blocks.DANDELION, Blocks.CORNFLOWER, Blocks.OXEYE_DAISY, Blocks.SHORT_GRASS,
            Blocks.SHORT_GRASS, Blocks.SHORT_GRASS};
        for (int i = 0; i < 700; i++) {
            BlockPos p = home.offset(random.nextInt(61) - 30, 0, random.nextInt(61) - 25);
            boolean inShot = Math.abs(p.getX() - home.getX()) <= 3 && p.getZ() - home.getZ() >= -4
                && p.getZ() - home.getZ() <= 9; // nothing may hide the ore in the first second
            if (!inShot) {
                level.setBlockAndUpdate(p, flowers[random.nextInt(flowers.length)].defaultBlockState());
            }
        }
        for (int i = 0; i < 60; i++) {
            double angle = random.nextDouble() * Math.PI * 2;
            double far = 19 + random.nextDouble() * 22;
            tree(level, orePos.offset((int) (Math.cos(angle) * far), 0, (int) (Math.sin(angle) * far)),
                4 + random.nextInt(2));
        }
        level.setBlockAndUpdate(orePos, Blocks.DIAMOND_ORE.defaultBlockState());
    }

    private void tree(ServerLevel level, BlockPos base, int height) {
        var leaves = Blocks.OAK_LEAVES.defaultBlockState().setValue(LeavesBlock.PERSISTENT, true);
        for (int dy = height - 2; dy <= height + 1; dy++) {
            int r = dy <= height - 1 ? 2 : 1;
            for (int dx = -r; dx <= r; dx++) {
                for (int dz = -r; dz <= r; dz++) {
                    if (Math.abs(dx) + Math.abs(dz) < r * 2) {
                        level.setBlockAndUpdate(base.offset(dx, dy, dz), leaves);
                    }
                }
            }
        }
        for (int dy = 0; dy < height; dy++) {
            level.setBlockAndUpdate(base.above(dy), Blocks.OAK_LOG.defaultBlockState());
        }
    }

    /** Story beats, on the server. */
    private void act(ServerPlayer player, int now) {
        ServerLevel level = player.serverLevel();
        for (Entity e : level.getAllEntities()) {
            if (e instanceof Mob && !(e instanceof RunawayOre)) {
                e.discard();
            }
        }
        if (now == 30) {
            player.setGameMode(GameType.CREATIVE);
            AttackBlockCallback.EVENT.invoker().interact(player, level, InteractionHand.MAIN_HAND, orePos,
                Direction.UP);
            player.setGameMode(GameType.SPECTATOR);
        }
        if (now == 72 || now == 114 || now == 156 || now == 210) {
            level.getEntities(Runaway.ORE, o -> !o.isBoss())
                .forEach(o -> o.hurt(level.damageSources().playerAttack(player), 1));
        }
    }

    /** Camera and event log, on the client. */
    private void film(Minecraft mc, int now) {
        RunawayOre small = null;
        RunawayOre boss = null;
        for (Entity e : mc.level.entitiesForRendering()) {
            if (e instanceof RunawayOre ore) {
                if (ore.getScale() > 2) {
                    boss = ore;
                } else {
                    small = ore;
                }
                String line = ore.getCustomName() == null ? "" : ore.getCustomName().getString();
                if (!line.equals(lines.put(ore.getId(), line)) && !line.isEmpty()) {
                    log((ore.getScale() > 2 ? "BOSS " : "SMALL ") + line);
                    if (ore.getScale() > 2 && line.equals("NOPE!")) {
                        yeetAt = now;
                    }
                }
            }
        }
        if (boss != null && !landed && boss.onGround()) {
            landed = true;
            log("LAND");
        }
        if (boss != null && landed && boss.getDeltaMovement().horizontalDistance() + Math.abs(boss.getX() - boss.xo)
                + Math.abs(boss.getZ() - boss.zo) > 0.05 && now % 14 == 0 && yeetAt < 0) {
            log("STEP");
        }

        double ground = orePos.getY();
        if (yeetAt >= 0 && boss != null) {
            // launched: fly up and back while the giant shrinks below
            Vec3 away = cam.subtract(boss.position()).multiply(1, 0, 1).normalize();
            double u = Math.min(1, (now - yeetAt) / 30.0);
            Vec3 spot = cam.add(away.scale(1.1 * (1 - u))).add(0, 1.5 * (1 - u), 0);
            look(mc, spot, boss.position().add(0, 2, 0), 0.5f);
        } else if (boss != null && small != null) {
            Vec3 spot = cam == null ? boss.position() : cam;
            Vec3 away = spot.subtract(boss.position()).multiply(1, 0, 1);
            if (landed && away.length() < 11) {
                spot = spot.add(away.normalize().scale(0.07)); // backing away from the giant
            }
            look(mc, new Vec3(spot.x, ground + 0.3, spot.z), boss.position().add(0, boss.getBbHeight() * 0.5, 0), 0.3f);
        } else if (small != null) {
            boolean close = lines.getOrDefault(small.getId(), "").startsWith("I have");
            Vec3 back = cam.subtract(small.position()).multiply(1, 0, 1).normalize().scale(close ? 3.6 : 5.0);
            Vec3 spot = new Vec3(small.getX() + back.x, ground + 0.4, small.getZ() + back.z);
            look(mc, cam.lerp(spot, 0.22), small.position().add(0, 0.9, 0), 0.4f);
        } else if (now < 30) {
            double z = orePos.getZ() - 5.5 + 2.6 * Math.min(1, now / 28.0);
            look(mc, new Vec3(orePos.getX() + 0.5, ground, z), Vec3.atCenterOf(orePos), 1);
        }
    }

    private void look(Minecraft mc, Vec3 spot, Vec3 target, float turn) {
        cam = spot;
        Vec3 d = target.subtract(spot.add(0, mc.player.getEyeHeight(), 0));
        float wantedYaw = (float) Math.toDegrees(Math.atan2(-d.x, d.z));
        float wantedPitch = (float) -Math.toDegrees(Math.atan2(d.y, d.horizontalDistance()));
        float delta = ((wantedYaw - yaw) % 360 + 540) % 360 - 180;
        yaw += delta * turn;
        pitch += (wantedPitch - pitch) * turn;
        mc.player.setPos(spot.x, spot.y, spot.z);
        mc.player.setDeltaMovement(Vec3.ZERO);
        mc.player.setYRot(yaw);
        mc.player.setXRot(pitch);
        mc.player.yHeadRot = yaw;
    }
}
