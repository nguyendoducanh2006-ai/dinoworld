package com.dinoworldteam.dinoworld.gameplay;
import com.dinoworldteam.dinoworld.DinoWorld;
import java.util.*;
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
    private boolean enraged;
    EraBoss(EntityType<? extends EraBoss> t,Level w,boolean frost){
        super(t,w);this.frost=frost;setPersistenceRequired();xpReward=140;
        bar=new ServerBossEvent(getName(),frost?BossEvent.BossBarColor.BLUE:BossEvent.BossBarColor.RED,BossEvent.BossBarOverlay.NOTCHED_10);
        for(String k:List.of("walk","idle","run","swim"))clips.put(k,RawAnimation.begin().thenLoop(prefix()+k));
    }
    public String id(){return frost?"boss_alpha_mammoth":"boss_tyrant_trex";}
    private String prefix(){return "animation."+id()+".";}
    static AttributeSupplier attributes(boolean ice){return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH,400).add(Attributes.ATTACK_DAMAGE,ice?17:21).add(Attributes.MOVEMENT_SPEED,ice?.24:.30).add(Attributes.FOLLOW_RANGE,52).add(Attributes.KNOCKBACK_RESISTANCE,.9).build();}
    @Override protected void registerGoals(){goalSelector.addGoal(0,new FloatGoal(this));goalSelector.addGoal(2,new MeleeAttackGoal(this,1.1,true));goalSelector.addGoal(6,new RandomStrollGoal(this,.85));targetSelector.addGoal(1,new HurtByTargetGoal(this));targetSelector.addGoal(2,new NearestAttackableTargetGoal<>(this,Player.class,true));}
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
    @Override public boolean doHurtTarget(Entity e){boolean hit=super.doHurtTarget(e);if(hit){triggerAnim("skill",frost?"attack_tusk_gore":"attack_crushing_bite");if(frost)e.push(0,.8,0);}return hit;}
    @Override protected void customServerAiStep(){
        super.customServerAiStep();bar.setProgress(getHealth()/getMaxHealth());
        if(!(level() instanceof ServerLevel w)||getTarget()==null)return;
        if(!enraged && getHealth()<200){enraged=true;triggerAnim("skill",frost?"charge_avalanche":"phase2_enrage");}
        if(++skillTick%(enraged?85:125)!=0)return;
        boolean roar=random.nextBoolean();
        triggerAnim("skill",frost?(roar?"blizzard_trumpet":"attack_frost_stomp"):(roar?"roar_shockwave":"attack_magma_stomp"));
        playSound(frost?SoundEvents.GOAT_SCREAMING_HORN_BREAK:SoundEvents.RAVAGER_ROAR,1.8f,.67f);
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
        for(String k:frost?List.of("blizzard_trumpet","attack_tusk_gore","attack_frost_stomp","charge_avalanche"):List.of("roar_shockwave","attack_crushing_bite","attack_magma_stomp","phase2_enrage"))controller.triggerableAnim(k,RawAnimation.begin().thenPlay(prefix()+k));
        c.add(controller);
    }
}
