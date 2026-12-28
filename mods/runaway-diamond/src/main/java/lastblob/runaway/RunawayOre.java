package lastblob.runaway;

import net.minecraft.ChatFormatting;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.util.DefaultRandomPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * A diamond ore with legs. Hits drive the story:
 * spawn "NOPE!", hit 1 taunt, hit 2 taunt, hit 3 begs, hit 4 calls Big Brother.
 */
public class RunawayOre extends PathfinderMob {
    private static final EntityDataAccessor<Boolean> BEGGING =
        SynchedEntityData.defineId(RunawayOre.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Boolean> DEEPSLATE =
        SynchedEntityData.defineId(RunawayOre.class, EntityDataSerializers.BOOLEAN);

    private static final double BOSS_SCALE = 5.0;
    /** Big text in the middle of the screen; /runaway titles off hides it for filming. */
    static boolean titles = true;

    private int hits;
    private int hitCooldown;
    private int callTimer = -1;
    private int bossAge = -1;
    private ServerPlayer target;

    public RunawayOre(EntityType<? extends RunawayOre> type, Level level) {
        super(type, level);
        setPersistenceRequired();
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(BEGGING, false);
        builder.define(DEEPSLATE, false);
    }

    public boolean isBegging() {
        return entityData.get(BEGGING);
    }

    public boolean isBoss() {
        return bossAge >= 0;
    }

    public BlockState body() {
        return (entityData.get(DEEPSLATE) ? Blocks.DEEPSLATE_DIAMOND_ORE : Blocks.DIAMOND_ORE).defaultBlockState();
    }

    public void escape(ServerPlayer player, BlockState state) {
        target = player;
        entityData.set(DEEPSLATE, state.is(Blocks.DEEPSLATE_DIAMOND_ORE));
        hitCooldown = 20;
        setDeltaMovement(0, 0.5, 0);
        say("NOPE!");
        title("NOPE!", ChatFormatting.AQUA);
        sound(SoundEvents.VILLAGER_NO, 1.5f, 1.6f);
    }

    private void becomeBoss(ServerPlayer player) {
        target = player;
        bossAge = 0;
        getAttribute(Attributes.SCALE).setBaseValue(BOSS_SCALE);
        say("WHO HIT MY BROTHER?");
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (!(source.getEntity() instanceof ServerPlayer player) || isBoss() || hitCooldown > 0) {
            return false;
        }
        target = player;
        hitCooldown = 15;
        hits++;
        setDeltaMovement(0, 0.45, 0);
        hasImpulse = true;
        switch (hits) {
            case 1 -> {
                say("HEY! STOP IT!");
                sound(SoundEvents.VILLAGER_HURT, 1.2f, 1.7f);
            }
            case 2 -> {
                say("you're SO slow lol");
                sound(SoundEvents.VILLAGER_YES, 1.2f, 1.8f);
            }
            case 3 -> {
                entityData.set(BEGGING, true);
                getNavigation().stop();
                say("I have kids!!");
                title("please...", ChatFormatting.WHITE);
                sound(SoundEvents.VILLAGER_AMBIENT, 1.2f, 1.9f);
            }
            case 4 -> {
                entityData.set(BEGGING, false);
                say("BIG BROTHER!!!");
                title("BIG BROTHER!!!", ChatFormatting.RED);
                sound(SoundEvents.VILLAGER_CELEBRATE, 2.0f, 1.5f);
                callTimer = 50;
            }
            default -> say("hehehe");
        }
        return false;
    }

    @Override
    public void tick() {
        super.tick();
        if (!(level() instanceof ServerLevel level)) {
            return;
        }
        if (hitCooldown > 0) {
            hitCooldown--;
        }
        if (target == null || target.isRemoved()) {
            return;
        }
        if (isBoss()) {
            chase(level);
            return;
        }
        if (callTimer > 0 && --callTimer == 0) {
            summonBrother(level);
        }
        lookAt(EntityAnchorArgument.Anchor.EYES, target.getEyePosition());
        if (isBegging()) {
            getNavigation().stop();
        } else if (distanceTo(target) < 9 && (getNavigation().isDone() || tickCount % 15 == 0)) {
            Vec3 away = DefaultRandomPos.getPosAway(this, 14, 5, target.position());
            if (away != null) {
                getNavigation().moveTo(away.x, away.y, away.z, 1.15 + 0.15 * Math.min(hits, 3));
            }
        }
    }

    private void summonBrother(ServerLevel level) {
        Vec3 look = Vec3.directionFromRotation(0, target.getYRot());
        Vec3 spot = target.position().add(look.scale(9));
        RunawayOre boss = Runaway.ORE.create(level);
        boss.entityData.set(DEEPSLATE, entityData.get(DEEPSLATE));
        boss.becomeBoss(target);
        // fall from as high as there is room for, so it also works in caves
        double height = 16;
        while (height > 0) {
            boss.moveTo(spot.x, target.getY() + height, spot.z, 0, 0);
            if (level.noCollision(boss)) {
                break;
            }
            height--;
        }
        level.addFreshEntity(boss);
    }

    private void chase(ServerLevel level) {
        bossAge++;
        if (bossAge > 20 && onGround() && getTags().add("landed")) {
            level.sendParticles(ParticleTypes.EXPLOSION_EMITTER, getX(), getY() + 1, getZ(), 3, 2, 0.5, 2, 0);
            sound(SoundEvents.GENERIC_EXPLODE.value(), 2.0f, 0.6f);
            title("...oh no.", ChatFormatting.GRAY);
            level.getEntities(Runaway.ORE, o -> !o.isBoss()).forEach(o -> ((RunawayOre) o).say("get him!!"));
        }
        Vec3 to = target.position().subtract(position()).multiply(1, 0, 1);
        lookAt(EntityAnchorArgument.Anchor.EYES, target.getEyePosition());
        if (bossAge > 55 && to.length() > 0.1) {
            Vec3 step = to.normalize().scale(0.23);
            setDeltaMovement(step.x, horizontalCollision && onGround() ? 0.9 : getDeltaMovement().y, step.z);
            if (bossAge % 14 == 0) {
                sound(SoundEvents.RAVAGER_STEP, 2.0f, 0.6f);
            }
        }
        if (bossAge > 55 && to.length() < getBbWidth() / 2 + 0.8 && !getTags().contains("yeeted")) {
            addTag("yeeted");
            Vec3 push = to.normalize().scale(1.4);
            target.setDeltaMovement(push.x, 1.7, push.z);
            target.hurtMarked = true; // sends the new velocity to the player's game
            say("NOPE!");
            title("NOPE!", ChatFormatting.RED);
            sound(SoundEvents.VILLAGER_NO, 3.0f, 0.5f);
            sound(SoundEvents.RAVAGER_ROAR, 1.5f, 1.0f);
            bossAge = 1000;
            level.getEntities(Runaway.ORE, o -> !o.isBoss()).forEach(o -> ((RunawayOre) o).say("hehehe"));
        }
        if (bossAge > 1060) {
            discard();
        }
    }

    private void say(String line) {
        setCustomName(Component.literal(line).withStyle(ChatFormatting.BOLD));
        setCustomNameVisible(true);
    }

    private void title(String line, ChatFormatting colour) {
        if (!titles) {
            return;
        }
        target.connection.send(new ClientboundSetTitlesAnimationPacket(0, 25, 8));
        target.connection.send(new ClientboundSetTitleTextPacket(
            Component.literal(line).withStyle(colour, ChatFormatting.BOLD)));
    }

    private void sound(SoundEvent event, float volume, float pitch) {
        level().playSound(null, getX(), getY(), getZ(), event, SoundSource.PLAYERS, volume, pitch);
    }

    @Override
    public boolean causeFallDamage(float distance, float multiplier, DamageSource source) {
        return false;
    }

    /** Runners belong to one recording session and are not saved with the world. */
    @Override
    public boolean shouldBeSaved() {
        return false;
    }
}
