package lastblob.doubledrops;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/** The n-th block you break drops 2^n items, shown as a growing pile. */
public class DoubleDrops implements ModInitializer {
    /** Caps keep the game from freezing while recording. */
    public static final int MAX_PER_BREAK = 512;
    public static final int MAX_ALIVE = 1500;

    private static final Map<UUID, Integer> broken = new HashMap<>();
    private static final Deque<ItemEntity> pile = new ArrayDeque<>();
    private static boolean enabled = true;

    @Override
    public void onInitialize() {
        PlayerBlockBreakEvents.AFTER.register((world, player, pos, state, entity) -> {
            if (enabled && world instanceof ServerLevel level && player instanceof ServerPlayer serverPlayer) {
                burst(level, serverPlayer, pos, state, entity);
            }
        });

        CommandRegistrationCallback.EVENT.register((dispatcher, access, environment) ->
            dispatcher.register(Commands.literal("double")
                .then(Commands.literal("reset").executes(context -> {
                    reset();
                    context.getSource().sendSystemMessage(Component.literal("Double Drops: reset"));
                    return 1;
                }))
                .then(Commands.literal("on").executes(context -> {
                    enabled = true;
                    return 1;
                }))
                .then(Commands.literal("off").executes(context -> {
                    enabled = false;
                    return 1;
                }))));
    }

    public static void reset() {
        broken.clear();
        pile.forEach(ItemEntity::discard);
        pile.clear();
    }

    private static void burst(ServerLevel level, ServerPlayer player, BlockPos pos, BlockState state,
                              BlockEntity blockEntity) {
        int n = broken.merge(player.getUUID(), 1, Integer::sum);
        int wanted = 1 << Math.min(n, 20);
        int multiplier = Math.min(wanted, MAX_PER_BREAK);

        List<ItemStack> drops = Block.getDrops(state, level, pos, blockEntity, player, player.getMainHandItem());
        if (drops.isEmpty()) {
            drops = List.of(new ItemStack(state.getBlock()));
        }
        // In survival the game already dropped one set itself.
        int extra = player.isCreative() ? multiplier : multiplier - 1;

        RandomSource random = level.getRandom();
        int spawned = 0;
        for (int i = 0; i < extra && spawned < MAX_PER_BREAK; i++) {
            for (ItemStack drop : drops) {
                if (drop.isEmpty() || spawned >= MAX_PER_BREAK) {
                    continue;
                }
                ItemEntity item = new ItemEntity(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5,
                    drop.copyWithCount(1),
                    (random.nextDouble() - 0.5) * 0.45,
                    0.25 + random.nextDouble() * 0.35,
                    (random.nextDouble() - 0.5) * 0.45);
                item.setNeverPickUp(); // stays on the ground and never merges, so the pile grows
                level.addFreshEntity(item);
                pile.add(item);
                spawned++;
            }
        }
        while (pile.size() > MAX_ALIVE) {
            pile.removeFirst().discard();
        }

        boolean max = wanted >= MAX_PER_BREAK;
        player.connection.send(new ClientboundSetTitlesAnimationPacket(0, 25, 8));
        player.connection.send(new ClientboundSetTitleTextPacket(
            Component.literal(max ? "x" + MAX_PER_BREAK + " MAX!" : "x" + multiplier)
                .withStyle(max ? ChatFormatting.RED : ChatFormatting.GOLD, ChatFormatting.BOLD)));
        float pitch = Math.min(2.0f, 0.6f + n * 0.16f);
        level.playSound(null, pos, SoundEvents.NOTE_BLOCK_PLING.value(), SoundSource.PLAYERS, 1.0f, pitch);
        if (max) {
            level.playSound(null, pos, SoundEvents.GENERIC_EXPLODE.value(), SoundSource.PLAYERS, 0.8f, 1.0f);
            level.sendParticles(ParticleTypes.TOTEM_OF_UNDYING, pos.getX() + 0.5, pos.getY() + 1.0,
                pos.getZ() + 0.5, 120, 0.5, 0.5, 0.5, 0.6);
        }
    }
}
