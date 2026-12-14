package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.PlayState;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Deep Dark final boss combining T-Rex skull & Sculk antlers, Spinosaurus
 * echo-crystal sail, Ankylosaurus armored plates/tail club, and Therizinosaurus
 * scythe claws, with an exposable Resonant Echo Core chest weak point.
 */
public final class SculkSovereignBoss extends Monster implements GeoEntity {
    private static final EntityDataAccessor<Integer> CORE_EXPOSED_TICKS =
            SynchedEntityData.defineId(SculkSovereignBoss.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> STAGGER_TICKS =
            SynchedEntityData.defineId(SculkSovereignBoss.class, EntityDataSerializers.INT);

    private static final RawAnimation ANIM_IDLE = RawAnimation.begin().thenLoop("animation.boss_sculk_sovereign.idle");
    private static final RawAnimation ANIM_WALK = RawAnimation.begin().thenLoop("animation.boss_sculk_sovereign.walk");

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private final ServerBossEvent bar = new ServerBossEvent(
            Component.translatable("entity.dinoworld.boss_sculk_sovereign"),
            BossEvent.BossBarColor.PURPLE,
            BossEvent.BossBarOverlay.NOTCHED_12
    );

    private int skillTick;
    private boolean tailNext;

    SculkSovereignBoss(EntityType<? extends SculkSovereignBoss> type, Level level) {
        super(type, level);
        setPersistenceRequired();
        xpReward = 400;
    }

    public static AttributeSupplier attributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 1000.0)
                .add(Attributes.ARMOR, 24.0)
                .add(Attributes.ARMOR_TOUGHNESS, 12.0)
                .add(Attributes.ATTACK_DAMAGE, 26.0)
                .add(Attributes.MOVEMENT_SPEED, 0.27)
                .add(Attributes.FOLLOW_RANGE, 56.0)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1.0)
                .build();
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(CORE_EXPOSED_TICKS, 0);
        builder.define(STAGGER_TICKS, 0);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("CoreExposedTicks", entityData.get(CORE_EXPOSED_TICKS));
        tag.putInt("StaggerTicks", entityData.get(STAGGER_TICKS));
        tag.putInt("SkillTick", skillTick);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        entityData.set(CORE_EXPOSED_TICKS, tag.getInt("CoreExposedTicks"));
        entityData.set(STAGGER_TICKS, tag.getInt("StaggerTicks"));
        skillTick = tag.getInt("SkillTick");
    }

    public boolean isCoreExposed() {
        return entityData.get(CORE_EXPOSED_TICKS) > 0;
    }

    public boolean isStaggered() {
        return entityData.get(STAGGER_TICKS) > 0;
    }

    public void exposeCore(int ticks) {
        int next = Math.max(entityData.get(CORE_EXPOSED_TICKS), ticks);
        boolean wasClosed = entityData.get(CORE_EXPOSED_TICKS) <= 0;
        entityData.set(CORE_EXPOSED_TICKS, next);
        if (wasClosed && !level().isClientSide) {
            triggerAnim("action", "core_expose");
            playSound(SoundEvents.WARDEN_HEARTBEAT, 2.0f, 0.8f);
        }
    }

    /** Front ~150 deg arc, projectiles, or Sonic Boom count as chest weak-point strikes. */
    public boolean isWeakPointHit(DamageSource source) {
        if (source.is(DamageTypeTags.IS_PROJECTILE)
                || source.is(DamageTypes.SONIC_BOOM)
                || source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return true;
        }
        Entity attacker = source.getEntity();
        if (attacker == null) {
            return false;
        }
        Vec3 toAttacker = new Vec3(attacker.getX() - getX(), 0.0, attacker.getZ() - getZ());
        if (toAttacker.lengthSqr() < 0.04) {
            return true;
        }
        float yawRad = getYRot() * Mth.DEG_TO_RAD;
        Vec3 forward = new Vec3(-Mth.sin(yawRad), 0.0, Mth.cos(yawRad));
        return toAttacker.normalize().dot(forward) >= 0.25;
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.15, true));
        goalSelector.addGoal(6, new RandomStrollGoal(this, 0.75));
        goalSelector.addGoal(7, new LookAtPlayerGoal(this, Player.class, 24.0f));
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    @Override
    public boolean removeWhenFarAway(double dist) {
        return false;
    }

    @Override
    public boolean shouldDespawnInPeaceful() {
        return false;
    }

    @Override
    public void startSeenByPlayer(ServerPlayer player) {
        super.startSeenByPlayer(player);
        bar.addPlayer(player);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        bar.removePlayer(player);
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        if (player.getItemInHand(hand).is(Expansion.item("field_scanner_book"))) {
            if (player instanceof ServerPlayer sp) {
                sp.sendSystemMessage(Component.translatable("msg.dinoworld.boss.sculk_scan",
                        String.format("%.0f/%.0f", getHealth(), getMaxHealth()),
                        Component.translatable(isCoreExposed() ? "scan.dinoworld.core_open" : "scan.dinoworld.core_closed"))
                        .withStyle(ChatFormatting.AQUA));
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        return super.mobInteract(player, hand);
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (level().isClientSide || amount <= 0.0f) {
            return super.hurt(source, amount);
        }
        if (source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return super.hurt(source, amount);
        }
        boolean exposedWeakHit = isCoreExposed() && isWeakPointHit(source);
        if (!isCoreExposed()) {
            amount *= 0.35f;
            playSound(SoundEvents.DEEPSLATE_BRICKS_HIT, 1.3f, 0.75f);
        } else if (exposedWeakHit) {
            amount *= 2.5f;
            entityData.set(STAGGER_TICKS, 50);
            triggerAnim("action", "stagger");
            playSound(SoundEvents.AMETHYST_CLUSTER_BREAK, 1.8f, 1.15f);
            if (level() instanceof ServerLevel sl) {
                Vec3 chestPos = getChestWorldPos();
                sl.sendParticles(ParticleTypes.SCULK_SOUL, chestPos.x, chestPos.y, chestPos.z, 22, 0.7, 0.7, 0.7, 0.06);
                sl.sendParticles(ParticleTypes.END_ROD, chestPos.x, chestPos.y, chestPos.z, 16, 0.6, 0.6, 0.6, 0.08);
            }
            if (source.getEntity() instanceof Player p) {
                p.removeEffect(MobEffects.DARKNESS);
                p.heal(3.0f);
                p.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 100, 1));
                p.displayClientMessage(Component.translatable("msg.dinoworld.boss.core_strike")
                        .withStyle(ChatFormatting.AQUA), true);
            }
        }
        return super.hurt(source, amount);
    }

    private Vec3 getChestWorldPos() {
        float yawRad = getYRot() * Mth.DEG_TO_RAD;
        double fx = -Mth.sin(yawRad) * 1.4;
        double fz = Mth.cos(yawRad) * 1.4;
        return new Vec3(getX() + fx, getY() + 2.9, getZ() + fz);
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        if (isStaggered()) {
            return false;
        }
        boolean hit = super.doHurtTarget(target);
        if (hit) {
            triggerAnim("action", "attack_claw_swipe");
        }
        return hit;
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        int exposed = entityData.get(CORE_EXPOSED_TICKS);
        if (exposed > 0) {
            entityData.set(CORE_EXPOSED_TICKS, exposed - 1);
            if (level() instanceof ServerLevel sl && exposed % 5 == 0) {
                Vec3 c = getChestWorldPos();
                sl.sendParticles(ParticleTypes.SCULK_SOUL, c.x, c.y, c.z, 4, 0.35, 0.35, 0.35, 0.02);
            }
        }
        int stagger = entityData.get(STAGGER_TICKS);
        if (stagger > 0) {
            entityData.set(STAGGER_TICKS, stagger - 1);
            getNavigation().stop();
        }

        bar.setProgress(getHealth() / getMaxHealth());
        bar.setColor(isCoreExposed() ? BossEvent.BossBarColor.BLUE : BossEvent.BossBarColor.PURPLE);
        bar.setName(Component.translatable(isCoreExposed()
                ? "entity.dinoworld.boss_sculk_sovereign.exposed"
                : "entity.dinoworld.boss_sculk_sovereign"));

        if (!(level() instanceof ServerLevel sl) || getTarget() == null || isStaggered()) {
            return;
        }
        double hpPct = getHealth() / getMaxHealth();
        int cadence = hpPct < 0.30 ? 65 : (hpPct < 0.65 ? 85 : 110);
        if (++skillTick % cadence != 0) {
            return;
        }
        boolean sonic = !tailNext;
        tailNext = !tailNext;
        if (sonic) {
            triggerAnim("action", "attack_sonic_roar");
            playSound(SoundEvents.WARDEN_SONIC_BOOM, 2.0f, 0.85f);
            for (int i = 0; i < 24; i++) {
                double a = i * Math.PI / 12.0;
                sl.sendParticles(ParticleTypes.SCULK_SOUL, getX() + Math.cos(a) * 4.5, getY() + 1.5,
                        getZ() + Math.sin(a) * 4.5, 4, 0.3, 0.5, 0.3, 0.05);
            }
            for (LivingEntity target : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(12.0),
                    p -> !p.isCreative() && !p.isSpectator())) {
                target.hurt(damageSources().sonicBoom(this), hpPct < 0.30 ? 12.0f : 9.0f);
                target.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 60, 0));
                Vec3 push = target.position().subtract(position()).normalize().scale(1.1);
                target.push(push.x, 0.45, push.z);
            }
        } else {
            triggerAnim("action", "attack_tail_slam");
            playSound(SoundEvents.RAVAGER_ROAR, 2.0f, 0.6f);
            for (int i = 0; i < 32; i++) {
                double a = i * Math.PI / 16.0;
                sl.sendParticles(ParticleTypes.SONIC_BOOM, getX() + Math.cos(a) * 5.0, getY() + 0.6,
                        getZ() + Math.sin(a) * 5.0, 1, 0.1, 0.1, 0.1, 0.0);
            }
            for (Player target : sl.getEntitiesOfClass(Player.class, getBoundingBox().inflate(8.5),
                    p -> !p.isCreative() && !p.isSpectator())) {
                target.hurt(damageSources().mobAttack(this), 14.0f);
                target.knockback(1.3, getX() - target.getX(), getZ() - target.getZ());
            }
        }
        // Expose Resonant Echo Core after committing to a major skill
        exposeCore(140);
    }

    @Override
    public void triggerAnim(String controller, String anim) {
        if (level() instanceof ServerLevel sl && sl.getServer() instanceof net.minecraft.gametest.framework.GameTestServer) {
            return;
        }
        GeoEntity.super.triggerAnim(controller, anim);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar registrar) {
        registrar.add(new AnimationController<>(this, "movement", 4,
                state -> state.setAndContinue(state.isMoving() ? ANIM_WALK : ANIM_IDLE)));
        var action = new AnimationController<SculkSovereignBoss>(this, "action", 2, state -> PlayState.STOP);
        for (String name : new String[]{
                "attack_claw_swipe", "attack_tail_slam", "attack_sonic_roar", "core_expose", "stagger"
        }) {
            action.triggerableAnim(name, RawAnimation.begin().thenPlay("animation.boss_sculk_sovereign." + name));
        }
        registrar.add(action);
    }
}
