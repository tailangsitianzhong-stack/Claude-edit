package lastblob.runaway;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.player.AttackBlockCallback;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.commands.Commands;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/** Hit diamond ore and it grows legs and runs. */
public class Runaway implements ModInitializer {
    public static final EntityType<RunawayOre> ORE = Registry.register(
        BuiltInRegistries.ENTITY_TYPE,
        ResourceLocation.fromNamespaceAndPath("runaway", "ore"),
        EntityType.Builder.of(RunawayOre::new, MobCategory.MISC).sized(0.9f, 1.35f).clientTrackingRange(10)
            .build("ore"));

    public static boolean isDiamondOre(BlockState state) {
        return state.is(Blocks.DIAMOND_ORE) || state.is(Blocks.DEEPSLATE_DIAMOND_ORE);
    }

    @Override
    public void onInitialize() {
        FabricDefaultAttributeRegistry.register(ORE, Mob.createMobAttributes()
            .add(Attributes.MAX_HEALTH, 20)
            .add(Attributes.MOVEMENT_SPEED, 0.3)
            .add(Attributes.FOLLOW_RANGE, 48)
            .add(Attributes.STEP_HEIGHT, 1.25));

        AttackBlockCallback.EVENT.register((player, world, hand, pos, direction) -> {
            BlockState state = world.getBlockState(pos);
            if (!isDiamondOre(state) || player.isSpectator()) {
                return InteractionResult.PASS;
            }
            if (world instanceof ServerLevel level && player instanceof ServerPlayer serverPlayer) {
                level.removeBlock(pos, false);
                RunawayOre ore = ORE.create(level);
                ore.moveTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, 0, 0);
                ore.escape(serverPlayer, state);
                level.addFreshEntity(ore);
            }
            return InteractionResult.SUCCESS; // stops the block from being mined
        });

        CommandRegistrationCallback.EVENT.register((dispatcher, access, environment) ->
            dispatcher.register(Commands.literal("runaway")
                .then(Commands.literal("reset").executes(context -> {
                    context.getSource().getLevel().getEntities(ORE, ore -> true)
                        .forEach(RunawayOre::discard);
                    return 1;
                }))
                .then(Commands.literal("titles")
                    .then(Commands.literal("on").executes(context -> {
                        RunawayOre.titles = true;
                        return 1;
                    }))
                    .then(Commands.literal("off").executes(context -> {
                        RunawayOre.titles = false;
                        return 1;
                    })))));
    }
}
