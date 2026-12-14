package com.dinoworldteam.dinoworld.gameplay;
import com.dinoworldteam.dinoworld.DinoWorld;
import java.util.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.network.chat.Component;
import net.minecraft.core.*;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.*;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.goal.target.*;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.effect.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.sounds.*;
import software.bernie.geckolib.animatable.*;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.*;
import software.bernie.geckolib.util.GeckoLibUtil;

public final class EraBoss extends Monster implements GeoEntity{
    public final boolean frost;
    private final AnimatableInstanceCache cache=GeckoLibUtil.createInstanceCache(this);
    private final ServerBossEvent bar;
    private final Map<String,RawAnimation> clips=new HashMap<>();
    private int skillTick;
    private int transitionTicks;
    private int auraTicks;
    private static final EntityDataAccessor<Boolean> ENRAGED =
            SynchedEntityData.defineId(EraBoss.class, EntityDataSerializers.BOOLEAN);
    private final EraBossPhase phase = new EraBossPhase(this);

    @Override protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(ENRAGED, false);
    }

    public boolean isEnraged() {
        return entityData.get(ENRAGED);
    }

    private void enterPhaseTwo(boolean announce) {
        entityData.set(ENRAGED, true);
        phase.applyBonuses();
        bar.setName(getName().copy().append(" · ").append(Component.translatable("scan.dinoworld.boss_enraged")));
        if (announce) {
            skillTick = 0;
            transitionTicks = frost ? 22 : 64;
            triggerAnim("skill", frost ? "charge_avalanche" : "phase2_enrage");
            playSound(frost ? SoundEvents.POLAR_BEAR_WARNING : SoundEvents.RAVAGER_ROAR, 2f, .6f);
        }
    }

    @Override public void tick() {
        if (!level().isClientSide && isAlive() && !isEnraged() && getHealth() <= getMaxHealth() * .5f)
            enterPhaseTwo(true);
        super.tick();
        if (!isAlive()) return;
        if (!level().isClientSide) {
            bar.setProgress(getHealth() / getMaxHealth());
        } else if (isEnraged()) {
            renderAura();
        }
    }

    // Client-local particles use the synced phase and body yaw. No world blocks change.
    private void renderAura() {
        double yaw = Math.toRadians(yBodyRot);
        boolean burst = ++auraTicks <= (frost ? 22 : 64);
        if (frost) {
            for (int i = 0; i < (burst ? 7 : 4); i++) {
                double angle = auraTicks * .17 + i * 2.4;
                double height = .6 + ((auraTicks + 11 * i) % 40) * .155;
                double radius = 3.2 + random.nextDouble() * .6;
                level().addParticle(ParticleTypes.SNOWFLAKE,
                        getX() + radius * Math.cos(angle), getY() + height, getZ() + radius * Math.sin(angle),
                        -.16 * Math.sin(angle), .065, .16 * Math.cos(angle));
            }
        } else {
            for (int i = 0; i < (burst ? 6 : 3); i++) {
                double along = random.nextDouble() * 8.5 - 5.5;
                double side = random.nextDouble() * .8 - .4;
                double height = 4.9 + along * .18 + random.nextDouble() * .36;
                level().addParticle(ParticleTypes.FLAME,
                        getX() - along * Math.sin(yaw) + side * Math.cos(yaw), getY() + height,
                        getZ() + along * Math.cos(yaw) + side * Math.sin(yaw), 0, .055, 0);
            }
        }
    }

    @Override public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("EraEnraged", isEnraged());
    }

    @Override public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.getBoolean("EraEnraged") || getHealth() <= getMaxHealth() * .5f) enterPhaseTwo(false);
    }

    EraBoss(EntityType<? extends EraBoss> t,Level w,boolean frost){
        super(t,w);this.frost=frost;setPersistenceRequired();xpReward=140;
        bar=new ServerBossEvent(getName(),frost?BossEvent.BossBarColor.BLUE:BossEvent.BossBarColor.RED,BossEvent.BossBarOverlay.NOTCHED_10);
        for(String k:List.of("walk","idle","run","swim"))clips.put(k,RawAnimation.begin().thenLoop(prefix()+k));
    }
    public String id(){return frost?"boss_alpha_mammoth":"boss_tyrant_trex";}
    private String prefix(){return "animation."+id()+".";}
    static AttributeSupplier attributes(boolean ice){return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH,400).add(Attributes.ATTACK_DAMAGE,ice?17:21).add(Attributes.MOVEMENT_SPEED,ice?.24:.30).add(Attributes.FOLLOW_RANGE,52).add(Attributes.KNOCKBACK_RESISTANCE,.9).build();}
    // Vanilla hardcodes 20 ticks in resetAttackCooldown, even when getAttackInterval is overridden.
    private final class EraMeleeGoal extends MeleeAttackGoal {
        private int readyAt;

        EraMeleeGoal() {
            super(EraBoss.this, 1.1, true);
        }

        @Override protected int getAttackInterval() {
            return isEnraged() ? 14 : 16;
        }

        @Override protected void resetAttackCooldown() {
            readyAt = tickCount + getAttackInterval();
        }

        @Override protected int getTicksUntilNextAttack() {
            return Math.max(0, readyAt - tickCount);
        }

        @Override protected boolean isTimeToAttack() {
            return transitionTicks == 0 && !phase.blocksMelee() && getTicksUntilNextAttack() == 0;
        }
    }

    @Override protected void registerGoals(){goalSelector.addGoal(0,new FloatGoal(this));goalSelector.addGoal(2,new EraMeleeGoal());goalSelector.addGoal(6,new RandomStrollGoal(this,.85));targetSelector.addGoal(1,new HurtByTargetGoal(this));targetSelector.addGoal(2,new NearestAttackableTargetGoal<>(this,Player.class,true));}
    @Override public boolean removeWhenFarAway(double dist){return false;}
    @Override public boolean shouldDespawnInPeaceful(){return false;}
    @Override public void startSeenByPlayer(ServerPlayer p){super.startSeenByPlayer(p);bar.addPlayer(p);}
    @Override public void stopSeenByPlayer(ServerPlayer p){super.stopSeenByPlayer(p);bar.removePlayer(p);}
    @Override protected InteractionResult mobInteract(Player p,InteractionHand hand){
        if(p.getItemInHand(hand).is(Expansion.item("field_scanner_book"))){
            if(p instanceof ServerPlayer sp)FieldScannerItem.scanBoss(this,sp,hand);
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        return super.mobInteract(p,hand);
    }
    @Override public boolean doHurtTarget(Entity e){if(transitionTicks > 0 || phase.blocksMelee())return false;boolean hit=super.doHurtTarget(e);if(hit){triggerAnim("skill",frost?"attack_tusk_gore":"attack_crushing_bite");if(frost)e.push(0,.8,0);}return hit;}
    @Override protected void customServerAiStep(){
        super.customServerAiStep();
        if (!(level() instanceof ServerLevel w)) return;
        if (transitionTicks > 0) {
            transitionTicks--;
            getNavigation().stop();
            return;
        }
        if (phase.charging()) {
            phase.advance(w);
            return;
        }
        if (getTarget() == null || ++skillTick < (isEnraged() ? 65 : 95)) return;
        skillTick = 0;
        if (isEnraged() && getTarget() instanceof Player p && phase.start(w, p)) return;
        boolean roar=random.nextBoolean();
        triggerAnim("skill",frost?(roar?"blizzard_trumpet":"attack_frost_stomp"):(roar?"roar_shockwave":"attack_magma_stomp"));
        playSound(frost?SoundEvents.POLAR_BEAR_WARNING:SoundEvents.RAVAGER_ROAR,1.8f,.67f);
        for(int i=0;i<36;i++){
            double a=i*Math.PI/18,x=getX()+6*Math.cos(a),z=getZ()+6*Math.sin(a);
            w.sendParticles(frost?ParticleTypes.SNOWFLAKE:ParticleTypes.POOF,x,getY()+.4,z,8,.35,roar?2:.35,.35,.07);
            if(frost&&!roar&&i%3==0){var p=BlockPos.containing(x,getY(),z);if(w.isEmptyBlock(p)&&!w.isEmptyBlock(p.below())){
                var spike=net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(DinoWorld.id("frost_spike"));w.setBlockAndUpdate(p,spike.defaultBlockState());w.scheduleTick(p,spike,70);
            }}
        }
        for(var p:w.getEntitiesOfClass(Player.class,getBoundingBox().inflate(roar?13:7),p->!p.isCreative()&&!p.isSpectator())){
            if(roar){p.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN,frost?100:35,frost?2:5));if(frost){p.setTicksFrozen(240);p.hurt(damageSources().freeze(),5);}}
            else{p.hurt(damageSources().mobAttack(this),frost?10:13);p.knockback(1.2,getX()-p.getX(),getZ()-p.getZ());}
        }
    }
    @Override public void triggerAnim(String controller,String anim){
        if(level() instanceof ServerLevel sl && sl.getServer() instanceof net.minecraft.gametest.framework.GameTestServer)return;
        GeoEntity.super.triggerAnim(controller,anim);
    }
    @Override public AnimatableInstanceCache getAnimatableInstanceCache(){return cache;}
    @Override public void registerControllers(AnimatableManager.ControllerRegistrar c){
        c.add(new AnimationController<EraBoss>(this,"movement",4,s->s.setAndContinue(clips.get(isInWater()?"swim":s.isMoving()?"walk":"idle"))));
        var controller=new AnimationController<EraBoss>(this,"skill",1,s->PlayState.STOP);
        for(String k:frost?List.of("blizzard_trumpet","attack_tusk_gore","attack_frost_stomp","charge_avalanche","attack_trunk_slam"):List.of("roar_shockwave","attack_crushing_bite","attack_magma_stomp","phase2_enrage","attack_tail_slam"))controller.triggerableAnim(k,RawAnimation.begin().thenPlay(prefix()+k));
        c.add(controller);
    }
}
