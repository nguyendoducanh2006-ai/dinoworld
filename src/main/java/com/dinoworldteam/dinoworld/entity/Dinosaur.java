package com.dinoworldteam.dinoworld.entity;
import com.dinoworldteam.dinoworld.gameplay.DinoConfig;

import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.gameplay.*;
import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import java.util.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.goal.target.*;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.AbstractFish;
import net.minecraft.world.effect.*;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.*;
import software.bernie.geckolib.animation.keyframe.event.SoundKeyframeEvent;
import software.bernie.geckolib.util.GeckoLibUtil;

public abstract class Dinosaur extends PathfinderMob implements GeoEntity, net.minecraft.world.entity.PlayerRideableJumping {
    private static final EntityDataAccessor<Integer> APPEARANCE = SynchedEntityData.defineId(Dinosaur.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<String> REST = SynchedEntityData.defineId(Dinosaur.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<Integer> GROWTH = SynchedEntityData.defineId(Dinosaur.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Boolean> STUNTED = SynchedEntityData.defineId(Dinosaur.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Integer> HUNGER = SynchedEntityData.defineId(Dinosaur.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> FRIENDLINESS = SynchedEntityData.defineId(Dinosaur.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Boolean> SADDLED = SynchedEntityData.defineId(Dinosaur.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Integer> MODE = SynchedEntityData.defineId(Dinosaur.class, EntityDataSerializers.INT);

    public enum BehaviorMode {
        WANDER("scan.dinoworld.free"),
        FOLLOW("scan.dinoworld.follow"),
        STAY("scan.dinoworld.stay"),
        GUARD("scan.dinoworld.guard");

        private final String langKey;
        BehaviorMode(String langKey) { this.langKey = langKey; }
        public String langKey() { return langKey; }
        public static BehaviorMode byId(int id) {
            BehaviorMode[] vals = values();
            return vals[Math.floorMod(id, vals.length)];
        }
    }

    private String saddleItemId = "dinoworld:dino_saddle";
    protected int jumpPowerPending;
    private int jumpCooldownTicks;
    private int mountAttackCooldown;
    private int mountRoarCooldown;
    public static final int MAX_JUVENILE_DAYS = 30;
    public static final int MAX_JUVENILE_TICKS = MAX_JUVENILE_DAYS * 24_000;
    public static final int GROWTH_SERUM_STEP = 5;
    public static final int GROWTH_SERUM_FRIENDLINESS_DELTA = -5;
    public static final int STUNT_ELIXIR_STEP = 5;
    private final Map<String, RawAnimation> loops = new HashMap<>();
    private final Map<String, RawAnimation> actions = new HashMap<>();
    private int juvenileTicks;
    // Store remaining growth in legacy 30-day units so changing config preserves existing pets.
    private int growthRemainder;
    private static final EntityDataAccessor<Optional<UUID>> OWNER=SynchedEntityData.defineId(Dinosaur.class,EntityDataSerializers.OPTIONAL_UUID);
    public UUID owner(){return entityData.get(OWNER).orElse(null);}
    private boolean sitting;
    private int nextSpit;
    private boolean submerged;
    private int restUntil;
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private final Species species;
    final Wildlife wildlife;
    private final SeekWaterGoal waterGoal=new SeekWaterGoal(this);
    public boolean seekingWater(){return waterGoal.moving();}
    private int nextBreathTick;

    protected Dinosaur(EntityType<? extends Dinosaur> type, Level level, Species species) {
        super(type, level);
        this.species = species;
        wildlife = new Wildlife(this);
        entityData.set(APPEARANCE, random.nextBoolean()?1:0);
        entityData.set(GROWTH, 100);
        entityData.set(STUNTED, false);
        entityData.set(HUNGER, 100);
        entityData.set(FRIENDLINESS, 60);
        com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(this).putInt("Hunger", 100);
        com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(this).putInt("Friendliness", 60);
        for (String clip : species.clips()) {
            String name = "animation." + species.id() + "." + clip;
            loops.put(clip, RawAnimation.begin().thenLoop(name));
            // A triggered action must release the pose even if its source clip loops
            // or holds its last frame. Continuous states use the movement controller.
            actions.put(clip, RawAnimation.begin().then(name, Animation.LoopType.PLAY_ONCE));
        }
        if (!species.id().equals("stellers_sea_cow") && !species.id().equals("dodo")) {
            goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.2, true));
            targetSelector.addGoal(1, new HurtByTargetGoal(this){
                @Override public boolean canUse(){return !Dinosaur.this.isBaby() && super.canUse();}
                @Override protected void alertOther(Mob ally,LivingEntity enemy){
                    if(ally instanceof Dinosaur d && d.getType()==getType() && Objects.equals(owner(), d.owner())
                            && DinoConfig.SOCIAL.get() && WildlifeProfiles.DATA.social(d.species())
                            && !d.isBaby() && !d.museum() && !Care.asleep(d) && !d.sitting() && !d.isAlliedTo(enemy))super.alertOther(ally,enemy);
                }
            }.setAlertOthers());
            targetSelector.addGoal(2, new GuardOwnerTargetGoal(this));
        }
        if (!species.habitat().equals("aquatic")) goalSelector.addGoal(1,waterGoal);
        goalSelector.addGoal(1,new FollowGroupGoal(this));
        goalSelector.addGoal(7, new LookAtPlayerGoal(this, Player.class, 7));
        goalSelector.addGoal(8, new RandomLookAroundGoal(this));
        if (!species.habitat().equals("aquatic") && !species.habitat().equals("flying")) {
            if (species.habitat().equals("land")) goalSelector.addGoal(0,new FloatGoal(this));
            goalSelector.addGoal(6,new WaterAvoidingRandomStrollGoal(this,.85));
        }
    }

    public boolean hasTerritory(){return owner()==null && DinoConfig.TERRITORIES.get() && WildlifeProfiles.DATA.territories().containsKey(species.id());}
    public boolean female(){return (entityData.get(APPEARANCE)&1)!=0;}
    public boolean museum(){return (entityData.get(APPEARANCE)&8)!=0;}
    public boolean rareMorph(){return (entityData.get(APPEARANCE)&16)!=0 && species.altMorphName()!=null && !species.altMorphName().isBlank();}
    public void setRareMorph(boolean rare){
        int bits=entityData.get(APPEARANCE);
        entityData.set(APPEARANCE, rare ? (bits|16) : (bits&~16));
    }
    public boolean sitting(){return sitting || behaviorMode() == BehaviorMode.STAY;}
    public BehaviorMode behaviorMode() { return BehaviorMode.byId(entityData.get(MODE)); }
    public void setBehaviorMode(BehaviorMode mode) {
        if (mode == null) mode = BehaviorMode.WANDER;
        entityData.set(MODE, mode.ordinal());
        this.sitting = (mode == BehaviorMode.STAY);
        com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(this).putBoolean("Following", mode == BehaviorMode.FOLLOW || mode == BehaviorMode.GUARD);
        if (mode == BehaviorMode.STAY) {
            setTarget(null);
            getNavigation().stop();
        }
    }
    public BehaviorMode cycleBehaviorMode() {
        BehaviorMode next = BehaviorMode.byId(behaviorMode().ordinal() + 1);
        setBehaviorMode(next);
        return next;
    }
    public void tickTargetSelector() { targetSelector.tick(); }
    public void restPose(String pose){entityData.set(REST,pose);}
    public void bond(Player p){entityData.set(OWNER,Optional.of(p.getUUID())); if(friendliness()<65) setFriendliness(65); setPersistenceRequired();}
    public int growth(){return entityData.get(GROWTH);}
    public boolean stunted(){return entityData.get(STUNTED);}
    public int hunger(){return entityData.get(HUNGER);}
    public int friendliness(){return entityData.get(FRIENDLINESS);}
    public void setHunger(int v){
        int c=Math.clamp(v,0,100);
        if(entityData.get(HUNGER)!=c) entityData.set(HUNGER,c);
        com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(this).putInt("Hunger",c);
    }
    public void setFriendliness(int v){
        int c=Math.clamp(v,0,100);
        if(entityData.get(FRIENDLINESS)!=c) entityData.set(FRIENDLINESS,c);
        com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(this).putInt("Friendliness",c);
    }
    public float growthScale(){return 0.35f + 0.65f*(growth()/100.0f);}
    public void applyGrowthSerum(net.minecraft.server.level.ServerPlayer sp){
        if (owner()!=null && !owner().equals(sp.getUUID())) return;
        entityData.set(STUNTED,false);
        int next=Math.min(100,growth()+GROWTH_SERUM_STEP);
        entityData.set(GROWTH,next);
        juvenileTicks=(int)((100L-next)*MAX_JUVENILE_TICKS/100L);
        int bits=entityData.get(APPEARANCE);
        entityData.set(APPEARANCE,next>=100?(bits&~4):(bits|4));
        refreshDimensions();
        Care.changeFriendliness(this,GROWTH_SERUM_FRIENDLINESS_DELTA);
        if(level() instanceof net.minecraft.server.level.ServerLevel sl){
            sl.sendParticles(net.minecraft.core.particles.ParticleTypes.HAPPY_VILLAGER,getX(),getY()+getBbHeight()*0.6,getZ(),10,0.4,0.4,0.4,0.05);
            sl.sendParticles(net.minecraft.core.particles.ParticleTypes.ANGRY_VILLAGER,getX(),getY()+getBbHeight()+0.2,getZ(),4,0.3,0.2,0.3,0.02);
        }
        level().playSound(null,blockPosition(),net.minecraft.sounds.SoundEvents.BREWING_STAND_BREW,net.minecraft.sounds.SoundSource.NEUTRAL,0.9f,1.25f);
        sp.displayClientMessage(Component.translatable("msg.dinoworld.growth_used",getName(),next,friendliness()),true);
    }
    public void applyStuntElixir(net.minecraft.server.level.ServerPlayer sp){
        if (owner()!=null && !owner().equals(sp.getUUID())) return;
        entityData.set(STUNTED,true);
        int next=Math.max(15,growth()-STUNT_ELIXIR_STEP);
        entityData.set(GROWTH,next);
        juvenileTicks=(int)((100L-next)*MAX_JUVENILE_TICKS/100L);
        if(next<60) entityData.set(APPEARANCE,entityData.get(APPEARANCE)|4);
        refreshDimensions();
        if(level() instanceof net.minecraft.server.level.ServerLevel sl){
            sl.sendParticles(net.minecraft.core.particles.ParticleTypes.SNOWFLAKE,getX(),getY()+getBbHeight()*0.6,getZ(),12,0.4,0.4,0.4,0.04);
        }
        level().playSound(null,blockPosition(),net.minecraft.sounds.SoundEvents.AMETHYST_BLOCK_CHIME,net.minecraft.sounds.SoundSource.NEUTRAL,0.9f,0.8f);
        sp.displayClientMessage(Component.translatable("msg.dinoworld.stunt_used",getName(),next),true);
    }
    public void perform(String... clips){triggerAnim("action",species.firstClip(clips));}
    @Override public void triggerAnim(String controller, String anim){
        if(level() instanceof net.minecraft.server.level.ServerLevel sl && sl.getServer() instanceof net.minecraft.gametest.framework.GameTestServer) return;
        GeoEntity.super.triggerAnim(controller, anim);
    }
    public Species species() { return species; }

    public static AttributeSupplier attributes(Species species) {
        return createMobAttributes()
                .add(Attributes.MAX_HEALTH, species.maxHealth())
                .add(Attributes.MOVEMENT_SPEED, species.moveSpeed())
                .add(Attributes.ATTACK_DAMAGE, species.attackDamage())
                .add(Attributes.FLYING_SPEED, species.moveSpeed()*1.4)
                .add(Attributes.ARMOR, species.id().equals("glyptodon") || species.id().equals("monostegotops") || species.id().equals("megarchelon") ? 16 : 0)
                .add(Attributes.STEP_HEIGHT, Math.max(1.0, Math.min(2.0, species.hitbox().height() * 0.45)))
                .add(Attributes.FOLLOW_RANGE, 24).build();
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(APPEARANCE,0);
        builder.define(REST,"");
        builder.define(OWNER,Optional.empty());
        builder.define(GROWTH,100);
        builder.define(STUNTED,false);
        builder.define(HUNGER,100);
        builder.define(FRIENDLINESS,60);
        builder.define(SADDLED,false);
        builder.define(MODE,BehaviorMode.WANDER.ordinal());
    }
    public boolean saddled() { return entityData.get(SADDLED); }
    public String saddleItemId() { return saddleItemId; }
    public boolean isSaddleItem(net.minecraft.world.item.ItemStack stack) {
        if (stack.isEmpty()) return false;
        return stack.is(net.minecraft.world.item.Items.SADDLE)
                || net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(stack.getItem()).toString().equals("dinoworld:dino_saddle");
    }
    public net.minecraft.world.item.ItemStack saddleStack() {
        var id = net.minecraft.resources.ResourceLocation.tryParse(saddleItemId);
        var item = id == null ? net.minecraft.world.item.Items.SADDLE
                : net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(id).filter(i -> i != net.minecraft.world.item.Items.AIR).orElse(net.minecraft.world.item.Items.SADDLE);
        return new net.minecraft.world.item.ItemStack(item);
    }
    public void setSaddled(boolean saddled, net.minecraft.world.item.Item item) {
        entityData.set(SADDLED, saddled);
        if (saddled && item != null && item != net.minecraft.world.item.Items.AIR) {
            saddleItemId = net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(item).toString();
        } else if (!saddled) {
            saddleItemId = "dinoworld:dino_saddle";
        }
        if (saddled) setPersistenceRequired();
    }
    public boolean isRideableAdult() { return species.canRide() && growth() >= 80; }
    public boolean canMountBy(Player p) {
        return p != null && p.getUUID().equals(owner()) && isRideableAdult() && saddled() && friendliness() >= 25 && !Care.asleep(this) && !museum();
    }

    public boolean sleeping(){return entityData.get(REST).equals("sleep") || Care.asleep(this);}
    public String skin() {
        int bits=entityData.get(APPEARANCE);
        if ((bits&8)!=0) return "skeleton";
        if (isBaby()) return "juvenile";
        if (rareMorph()) return species.altMorphName();
        boolean fem = (bits&1)!=0;
        if (sleeping()) return fem ? "female_sleeping" : "male_sleeping";
        return fem ? "female" : "male";
    }

    public void hatch() {
        juvenileTicks=MAX_JUVENILE_TICKS;
        entityData.set(GROWTH,0);
        entityData.set(STUNTED,false);
        entityData.set(APPEARANCE,entityData.get(APPEARANCE)|4);
        setFriendliness(75);
        setPersistenceRequired();
        refreshDimensions();
    }

    @Override public boolean isBaby() { return (entityData.get(APPEARANCE)&4)!=0; }
    @Override public float getAgeScale() { return growthScale(); }

    @Override public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("Appearance",entityData.get(APPEARANCE));
        tag.putInt("JuvenileTicks",juvenileTicks);
        tag.putInt("GrowthRemainder",growthRemainder);
        tag.putInt("Growth",growth());
        tag.putBoolean("Stunted",stunted());
        tag.putInt("Friendliness",friendliness());
        tag.putInt("HungerSync",hunger());
        tag.putBoolean("Skeleton", (entityData.get(APPEARANCE)&8)!=0);
        tag.putBoolean("Sitting",sitting);
        tag.putInt("BehaviorMode",behaviorMode().ordinal());
        tag.putBoolean("Saddled",saddled());
        if (saddled()) tag.putString("SaddleItem",saddleItemId);
        if (owner()!=null) tag.putUUID("TameOwner", owner());
    }
    @Override public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if(tag.contains("Appearance")) entityData.set(APPEARANCE,tag.getInt("Appearance"));
        if(tag.getBoolean("Skeleton")) {entityData.set(APPEARANCE,entityData.get(APPEARANCE)|8);setNoAi(true);}
        entityData.set(OWNER,tag.hasUUID("TameOwner")?Optional.of(tag.getUUID("TameOwner")):Optional.empty());
        if(Care.asleep(this) && !museum()){setNoAi(true);restPose("sleep");}
        juvenileTicks=tag.getInt("JuvenileTicks");
        growthRemainder=Math.clamp(tag.getInt("GrowthRemainder"),0,179);
        int g=tag.contains("Growth")?tag.getInt("Growth"):(juvenileTicks>0?Math.clamp(100-(int)((long)juvenileTicks*100L/MAX_JUVENILE_TICKS),0,100):(isBaby()?35:100));
        entityData.set(GROWTH,Math.clamp(g,0,100));
        entityData.set(STUNTED,tag.getBoolean("Stunted"));
        setFriendliness(tag.contains("Friendliness")?tag.getInt("Friendliness"):60);
        if(tag.contains("HungerSync")) setHunger(tag.getInt("HungerSync"));
        else if(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(this).contains("Hunger")) setHunger(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(this).getInt("Hunger"));
        sitting=tag.getBoolean("Sitting");
        if (tag.contains("BehaviorMode")) {
            setBehaviorMode(BehaviorMode.byId(tag.getInt("BehaviorMode")));
        } else if (sitting) {
            setBehaviorMode(BehaviorMode.STAY);
        } else if (com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(this).getBoolean("Following")) {
            setBehaviorMode(BehaviorMode.FOLLOW);
        } else {
            setBehaviorMode(BehaviorMode.WANDER);
        }
        entityData.set(SADDLED,tag.getBoolean("Saddled"));
        if(tag.contains("SaddleItem")) saddleItemId=tag.getString("SaddleItem");
        if(owner()!=null || museum() || saddled() || growth()<100) setPersistenceRequired();
        refreshDimensions();
    }

    @Override
    public boolean removeWhenFarAway(double distanceToClosestPlayer) {
        return owner()==null && !museum() && !saddled() && growth()>=100 && !isPersistenceRequired()
                && EraEcology.outsideRefuge(level(),distanceToClosestPlayer);
    }

    @Override public boolean isAlliedTo(Entity entity) {
        if(friendliness()<20 && owner()!=null && owner().equals(entity.getUUID())) return false;
        return (owner()!=null && (owner().equals(entity.getUUID()) || entity instanceof Dinosaur d && owner().equals(d.owner()))) || super.isAlliedTo(entity);
    }

    @Override protected InteractionResult mobInteract(Player p, InteractionHand hand) {
        var item=p.getItemInHand(hand);
        if(item.is(Expansion.item("field_scanner_book"))){
            if(p instanceof net.minecraft.server.level.ServerPlayer sp){
                if(p.isShiftKeyDown() && p.getUUID().equals(owner())){
                    BehaviorMode next = cycleBehaviorMode();
                    var state=Component.translatable(next.langKey());
                    sp.displayClientMessage(Component.translatable("scan.dinoworld.order_changed",getName(),state),true);
                    level().playSound(null,blockPosition(),net.minecraft.sounds.SoundEvents.EXPERIENCE_ORB_PICKUP,net.minecraft.sounds.SoundSource.PLAYERS,0.7f,1.2f);
                } else Care.scan(this,sp,hand);
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if (owner()!=null && !owner().equals(p.getUUID())
                && (item.is(Expansion.item("growth_serum")) || item.is(Expansion.item("stunt_elixir")))) {
            if (!level().isClientSide) p.displayClientMessage(Component.translatable("msg.dinoworld.growth_owner"), true);
            return InteractionResult.FAIL;
        }
        if(item.is(Expansion.item("growth_serum")) && !museum() && (growth()<100 || stunted())){
            if(p instanceof net.minecraft.server.level.ServerPlayer sp){
                applyGrowthSerum(sp);
                item.consume(1,p);
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if(item.is(Expansion.item("stunt_elixir")) && !museum() && (growth()>15 || !stunted())){
            if(p instanceof net.minecraft.server.level.ServerPlayer sp){
                applyStuntElixir(sp);
                item.consume(1,p);
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if(Care.tame(this,p,item))return InteractionResult.sidedSuccess(level().isClientSide);
        int nutrition=FoodRules.nutrition(species,item);boolean food=nutrition>0;
        var potion=item.get(DataComponents.POTION_CONTENTS);
        boolean water=item.is(Items.POTION) && potion!=null && potion.is(Potions.WATER);
        if(nutrition==45 && p.isShiftKeyDown() && p.getUUID().equals(owner())
                && DinoConfig.BREEDING.get()) {
            if(level() instanceof net.minecraft.server.level.ServerLevel world)
                WildlifeBreeding.offer(world,this,p,item);
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if(food || water) {
            if(!level().isClientSide) {
                Care.feed(this,nutrition,water);
                float healAmt = (owner() != null && nutrition >= 45) ? Math.max(4.0f, getMaxHealth() * 0.12f) : 3.0f;
                heal(healAmt); setTarget(null);
                String clip=species.firstClip(food?"eat":"drink",food?"eat_swallow":"drink");
                triggerAnim("action",clip);
                if(water) {
                    p.setItemInHand(hand,net.minecraft.world.item.ItemUtils.createFilledResult(item,p,new net.minecraft.world.item.ItemStack(Items.GLASS_BOTTLE)));
                } else item.consume(1,p);
                if(p instanceof net.minecraft.server.level.ServerPlayer sp){
                    sp.displayClientMessage(Component.translatable("msg.dinoworld.fed_status",hunger(),friendliness()),true);
                }
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if (owner() != null && !p.getUUID().equals(owner()) && !museum() && (isSaddleItem(item) || item.isEmpty())) {
            if (!level().isClientSide) p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.not_owner"), true);
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if (isSaddleItem(item)) {
            if (!level().isClientSide) {
                if (!p.getUUID().equals(owner())) {
                    p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.not_owner"), true);
                } else if (!species.canRide()) {
                    p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.too_small", getDisplayName()), true);
                } else if (!isRideableAdult()) {
                    p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.too_young", getDisplayName()), true);
                } else if (saddled()) {
                    p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.already_saddled", getDisplayName()), true);
                } else {
                    setSaddled(true, item.getItem());
                    if (!p.getAbilities().instabuild) item.shrink(1);
                    playSound(net.minecraft.sounds.SoundEvents.HORSE_SADDLE, 1.0f, 1.0f);
                    p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.saddled", getDisplayName()), true);
                }
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if (p.getUUID().equals(owner()) && p.isShiftKeyDown() && item.is(net.minecraft.world.item.Items.SHEARS) && saddled()) {
            if (!level().isClientSide) {
                ejectPassengers();
                spawnAtLocation(saddleStack());
                setSaddled(false, net.minecraft.world.item.Items.AIR);
                playSound(net.minecraft.sounds.SoundEvents.SHEEP_SHEAR, 1.0f, 1.0f);
                p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.unsaddled", getDisplayName()), true);
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if(p.getUUID().equals(owner()) && item.isEmpty()) {
            if(!level().isClientSide) {
                if(species.canRide() && !p.isShiftKeyDown()) {
                    if (!isRideableAdult()) {
                        p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.too_young", getDisplayName()), true);
                    } else if (!saddled()) {
                        p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.need_saddle", getDisplayName()), true);
                    } else if (friendliness() < 25) {
                        p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.low_friendliness", getDisplayName()), true);
                    } else if (Care.asleep(this)) {
                        p.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.sleeping", getDisplayName()), true);
                    } else {
                        if (behaviorMode() == BehaviorMode.STAY) {
                            setBehaviorMode(BehaviorMode.WANDER);
                        }
                        p.setYRot(getYRot());
                        p.setXRot(getXRot());
                        p.startRiding(this);
                    }
                } else {
                    BehaviorMode next = cycleBehaviorMode();
                    p.displayClientMessage(Component.translatable("scan.dinoworld.order_changed", getName(), Component.translatable(next.langKey())), true);
                }
            }
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        return super.mobInteract(p,hand);
    }

    @Override protected boolean canAddPassenger(net.minecraft.world.entity.Entity passenger) {
        return super.canAddPassenger(passenger) && passenger instanceof Player p && canMountBy(p);
    }
    @Override protected Vec3 getPassengerAttachmentPoint(net.minecraft.world.entity.Entity passenger, net.minecraft.world.entity.EntityDimensions dimensions, float partialTick) {
        return new Vec3(0.0, dimensions.height() * (this instanceof PrehistoricFlyingEntity ? 0.62 : 0.82), 0.0);
    }
    @Override protected void dropCustomDeathLoot(net.minecraft.server.level.ServerLevel level, net.minecraft.world.damagesource.DamageSource source, boolean recentlyHit) {
        super.dropCustomDeathLoot(level, source, recentlyHit);
        if (saddled()) {
            spawnAtLocation(saddleStack());
            setSaddled(false, net.minecraft.world.item.Items.AIR);
        }
    }

    @Override public LivingEntity getControllingPassenger() {
        return getFirstPassenger() instanceof Player p && p.getUUID().equals(owner()) && saddled() && friendliness() >= 20 ? p : null;
    }
    @Override protected Vec3 getRiddenInput(Player p,Vec3 ignored) {
        return new Vec3(p.xxa * 0.5, 0, p.zza < 0 ? p.zza * 0.45 : p.zza);
    }
    @Override protected float getRiddenSpeed(Player p) {
        return (float) (getAttributeValue(Attributes.MOVEMENT_SPEED) * 1.15);
    }
    @Override protected void tickRidden(Player p, Vec3 input) {
        super.tickRidden(p, input);
        setYRot(p.getYRot());
        yBodyRot = getYRot();
        yHeadRot = getYRot();
        setXRot(p.getXRot() * 0.5f);
        if (jumpCooldownTicks > 0) jumpCooldownTicks--;
        if (jumpPowerPending > 0) {
            double power = jumpPowerPending / 100.0;
            jumpPowerPending = 0;
            jumpCooldownTicks = 10;
            if (this instanceof PrehistoricFlyingEntity) {
                setOnGround(false);
                setNoGravity(true);
                Vec3 dm = getDeltaMovement();
                setDeltaMovement(dm.x, Math.max(dm.y, 0.35 + 0.35 * power), dm.z);
            } else if (isInWater()) {
                Vec3 dm = getDeltaMovement();
                setDeltaMovement(dm.x, 0.35 + 0.35 * power, dm.z);
            } else if (onGround()) {
                Vec3 fwd = Vec3.directionFromRotation(0, p.getYRot()).scale(0.18 * power);
                setDeltaMovement(getDeltaMovement().x + fwd.x, 0.48 + 0.42 * power, getDeltaMovement().z + fwd.z);
                hasImpulse = true;
            }
        }
    }
    @Override public void onPlayerJump(int jumpPower) {
        if (!canJump()) return;
        this.jumpPowerPending = Math.min(Math.max(jumpPower, 0), 100);
    }
    @Override public boolean canJump() {
        return saddled() && !Care.asleep(this) && jumpCooldownTicks <= 0;
    }
    @Override public void handleStartJump(int jumpPower) {
        if (this instanceof PrehistoricFlyingEntity) {
            this.jumpPowerPending = Math.max(this.jumpPowerPending, Math.max(jumpPower, 30));
        }
    }
    @Override public void handleStopJump() {}
    @Override public int getJumpCooldown() {
        return jumpCooldownTicks;
    }

    @Override public void aiStep() {
        super.aiStep();
        if (level() instanceof net.minecraft.server.level.ServerLevel world) wildlife.tick(world);
        Care.tick(this);
        if(level() instanceof net.minecraft.server.level.ServerLevel world && !isNoAi()) WildlifeBreeding.tick(world,this);
        if(level().isClientSide || isNoAi()) return;
        if (mountAttackCooldown > 0) mountAttackCooldown--;
        if (mountRoarCooldown > 0) mountRoarCooldown--;
        if (isVehicle() && (!isRideableAdult() || !saddled() || friendliness() < 20 || Care.asleep(this) || !(getControllingPassenger() instanceof Player p && p.getUUID().equals(owner())))) {
            net.minecraft.world.entity.Entity rider = getFirstPassenger();
            boolean lowFriendliness = friendliness() < 20;
            ejectPassengers();
            if (rider instanceof Player rp && lowFriendliness) {
                rp.displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.ride.bucked", getDisplayName()), true);
            }
        }
        if(!stunted() && juvenileTicks>0){
            int days = DinoConfig.GROWTH.get();
            growthRemainder += MAX_JUVENILE_DAYS;
            juvenileTicks = Math.max(0, juvenileTicks - growthRemainder / days);
            growthRemainder %= days;
            int pct=juvenileTicks==0?100:Math.clamp(100-(int)((long)juvenileTicks*100L/MAX_JUVENILE_TICKS),0,99);
            int prev=growth();
            if(pct!=prev){
                entityData.set(GROWTH,pct);
                if(pct==100 || pct/5!=prev/5) refreshDimensions();
            }
            if(juvenileTicks==0){
                entityData.set(APPEARANCE,entityData.get(APPEARANCE)&~4);
                refreshDimensions();
            }
        }
        if(submerged && !isUnderWater() && isInWater() && species.clips().contains("surface_breathe"))triggerAnim("action","surface_breathe");
        submerged=isUnderWater();
        boolean nocturnal=WildlifeProfiles.DATA.nightHunters().contains(species.id());
        boolean restingTime=nocturnal?level().isDay():level().isNight();
        if(tickCount%120==0 && restingTime && getTarget()==null && hurtTime==0 && random.nextInt(4)==0 && (onGround()||isInWater()))
            restUntil=tickCount+200+random.nextInt(200);
        String rest="";
        if(getTarget()==null && hurtTime==0 && !isVehicle()) {
            if(sitting)rest=species.firstClip("sit","coil_rest");
            else if(tickCount<restUntil && restingTime)rest=species.firstClip("sleep","idle");
        }
        if(!rest.isEmpty())getNavigation().stop();
        if(rest.isEmpty() && getTarget()==null && !isVehicle() && tickCount%160==0 && random.nextInt(4)==0){
            String behavior=null;
            var below=level().getBlockState(blockPosition().below());
            if(!species.predator() && (below.is(net.minecraft.world.level.block.Blocks.GRASS_BLOCK) ||
                    level().getBlockState(blockPosition()).is(net.minecraft.world.level.block.Blocks.KELP_PLANT)))
                behavior=species.firstClip("kelp_graze","sponge_graze","eat","browse_high");
            if(!isInWater() && species.clips().contains("drink"))
                for(var direction:net.minecraft.core.Direction.Plane.HORIZONTAL)
                    if(level().getFluidState(blockPosition().relative(direction).below()).is(FluidTags.WATER))behavior="drink";
            if(behavior==null && species.id().equals("thylacine"))behavior="wide_yawn";
            if(behavior==null && species.clips().contains("sit") && onGround()){behavior="sit";}
            if(behavior!=null) {getNavigation().stop();triggerAnim("action",behavior);}
        }
        if(!entityData.get(REST).equals(rest))entityData.set(REST,rest);
        if(species.id().equals("dilophosaurus") && getTarget()!=null && tickCount>=nextSpit
                && distanceToSqr(getTarget())<100 && hasLineOfSight(getTarget())) {
            nextSpit=tickCount+100;
            var victim=getTarget();
            var dart=new net.minecraft.world.entity.projectile.Snowball(level(),this);
            dart.addTag("dinoworld_venom");dart.shoot(victim.getX()-getX(),victim.getEyeY()-dart.getY()+.15,victim.getZ()-getZ(),1.4f,1);
            level().addFreshEntity(dart);triggerAnim("action","venom_spit");
        }
    }

    @Override protected net.minecraft.world.phys.AABB getAttackBoundingBox(){
        var bounds=super.getAttackBoundingBox();
        return species!=null && species.id().equals("therizinosaurus")?bounds.inflate(1.4,.15,1.4):bounds;
    }

    @Override public boolean doHurtTarget(Entity target) {
        if (Care.asleep(this) || museum() || isVehicle() || isBaby()) return false;
        boolean hit=super.doHurtTarget(target);
        if(hit && species.predator() && target instanceof LivingEntity prey && !prey.isAlive()){wildlife.shareMeal(prey);Care.eatPrey(this,35);perform("eat","eat_swallow");}
        if(hit && !species.attacks().isEmpty()) {
            String clip=species.attacks().get(random.nextInt(species.attacks().size()));
            if(clip.equals("venom_spit"))clip=species.firstClip("attack_bite");
            triggerAnim("action",clip);
            if(clip.contains("stomp") || clip.contains("tail_sweep")){
                for(var other:level().getEntitiesOfClass(LivingEntity.class,getBoundingBox().inflate(2,1,2),
                        e->e!=this && e!=target && e.getType()!=getType() && !isAlliedTo(e)
                                && !(e instanceof Dinosaur d && (d.owner()!=null || d.museum())))){
                    other.hurt(damageSources().mobAttack(this),(float)species.attackDamage()*.4f);
                    other.knockback(.6,getX()-other.getX(),getZ()-other.getZ());
                }
            }
            if(target instanceof LivingEntity living) {
                if(species.id().equals("pulmonoscorpius"))living.addEffect(new MobEffectInstance(MobEffects.POISON,80));
                if(clip.equals("death_roll") || clip.equals("constrict_wrap"))living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN,50,2));
                if(clip.contains("stomp") || clip.contains("gore") || clip.contains("ram") || clip.contains("tail"))living.knockback(.85,getX()-living.getX(),getZ()-living.getZ());
                if(species.id().equals("indominus_rex"))addEffect(new MobEffectInstance(MobEffects.INVISIBILITY,50));
                if(species.id().equals("dunkleosaurus"))living.hurt(damageSources().magic(),3);
            }
        }
        return hit;
    }

    public boolean performMountedAttack(net.minecraft.server.level.ServerPlayer rider) {
        if (rider == null || !(level() instanceof net.minecraft.server.level.ServerLevel sl)) return false;
        if (getControllingPassenger() != rider || mountAttackCooldown > 0 || Care.asleep(this) || museum()) return false;
        if (species.id().equals("stellers_sea_cow") || species.id().equals("dodo")) return false;
        mountAttackCooldown = 24;
        String clip = species.attacks().isEmpty()
                ? species.firstClip("attack_bite", "attack_gore", "attack_stomp")
                : species.attacks().get(random.nextInt(species.attacks().size()));
        if (clip.equals("venom_spit")) clip = species.firstClip("attack_bite");
        triggerAnim("action", clip);

        double reach = Math.max(3.6, getBbWidth() * 1.45);
        Vec3 forward = Vec3.directionFromRotation(0, getYRot()).normalize();
        Vec3 center = position().add(forward.scale(reach * 0.55));
        var box = new net.minecraft.world.phys.AABB(center, center).inflate(reach * 0.55, Math.max(1.8, getBbHeight() * 0.6), reach * 0.55);
        float dmg = (float) Math.max(4.0, species.attackDamage());
        for (LivingEntity target : sl.getEntitiesOfClass(LivingEntity.class, box,
                e -> e != this && e != rider && e.isAlive() && !isAlliedTo(e)
                        && !(e instanceof Dinosaur d && (d.museum() || Objects.equals(owner(), d.owner()))))) {
            if (target.hurt(damageSources().mobAttack(this), dmg)) {
                target.knockback(0.65, getX() - target.getX(), getZ() - target.getZ());
                if (species.id().equals("pulmonoscorpius")) target.addEffect(new MobEffectInstance(MobEffects.POISON, 80));
                if (clip.equals("death_roll") || clip.equals("constrict_wrap")) target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 50, 2));
            }
        }
        sl.playSound(null, blockPosition(), net.minecraft.sounds.SoundEvents.PLAYER_ATTACK_STRONG, net.minecraft.sounds.SoundSource.NEUTRAL, 0.9f, 0.85f);
        sl.sendParticles(net.minecraft.core.particles.ParticleTypes.SWEEP_ATTACK, center.x, getY() + getBbHeight() * 0.55, center.z, 2, 0.4, 0.2, 0.4, 0.0);
        return true;
    }

    public boolean performMountedRoar(net.minecraft.server.level.ServerPlayer rider) {
        if (rider == null || !(level() instanceof net.minecraft.server.level.ServerLevel sl)) return false;
        if (getControllingPassenger() != rider || mountRoarCooldown > 0 || Care.asleep(this) || museum()) return false;
        mountRoarCooldown = 80;
        perform("roar", "threat_display", "call", "idle");
        sl.playSound(null, blockPosition(), net.minecraft.sounds.SoundEvents.RAVAGER_ROAR, net.minecraft.sounds.SoundSource.NEUTRAL, 1.15f, Math.clamp(1.25f - getBbHeight() * 0.12f, 0.55f, 1.35f));
        sl.sendParticles(net.minecraft.core.particles.ParticleTypes.SONIC_BOOM, getX(), getY() + getBbHeight() * 0.65, getZ(), 1, 0, 0, 0, 0);
        sl.sendParticles(net.minecraft.core.particles.ParticleTypes.CLOUD, getX(), getY() + getBbHeight() * 0.5, getZ(), 14, 1.2, 0.5, 1.2, 0.08);
        var box = getBoundingBox().inflate(14.0, 5.0, 14.0);
        for (LivingEntity other : sl.getEntitiesOfClass(LivingEntity.class, box,
                e -> e != this && e != rider && e.isAlive() && !isAlliedTo(e)
                        && !(e instanceof EraBoss)
                        && !(e instanceof Player)
                        && !(e instanceof Dinosaur d && (d.museum() || Objects.equals(owner(), d.owner()))))) {
            if (other.getMaxHealth() <= getMaxHealth() * 1.1f) {
                other.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 100, 1));
                other.knockback(0.9, getX() - other.getX(), getZ() - other.getZ());
                if (other instanceof Mob m && m.getTarget() == rider) {
                    m.setTarget(null);
                }
            }
        }
        return true;
    }

    private static final class GuardOwnerTargetGoal extends TargetGoal {
        private final Dinosaur dino;
        private LivingEntity chosen;
        private int lastOwnerHurtTimestamp = -1;
        private int lastOwnerAttackTimestamp = -1;

        GuardOwnerTargetGoal(Dinosaur dino) {
            super(dino, false);
            this.dino = dino;
            this.setFlags(java.util.EnumSet.of(net.minecraft.world.entity.ai.goal.Goal.Flag.TARGET));
        }

        @Override
        public boolean canUse() {
            if (dino.owner() == null || dino.behaviorMode() != BehaviorMode.GUARD
                    || dino.isBaby() || dino.museum() || Care.asleep(dino)
                    || dino.friendliness() < 25 || dino.isVehicle()) {
                return false;
            }
            Player owner = dino.level().getPlayerByUUID(dino.owner());
            if (owner == null || !owner.isAlive() || owner.level() != dino.level() || dino.distanceToSqr(owner) > 28 * 28) {
                return false;
            }
            LivingEntity attacker = owner.getLastHurtByMob();
            int hurtTs = owner.getLastHurtByMobTimestamp();
            if (attacker != null && hurtTs != lastOwnerHurtTimestamp && isValidGuardTarget(owner, attacker)) {
                chosen = attacker;
                lastOwnerHurtTimestamp = hurtTs;
                return true;
            }
            LivingEntity victim = owner.getLastHurtMob();
            int atkTs = owner.getLastHurtMobTimestamp();
            if (victim != null && atkTs != lastOwnerAttackTimestamp && isValidGuardTarget(owner, victim)) {
                chosen = victim;
                lastOwnerAttackTimestamp = atkTs;
                return true;
            }
            return false;
        }

        private boolean isValidGuardTarget(Player owner, LivingEntity candidate) {
            if (candidate == null || !candidate.isAlive() || candidate == dino || candidate == owner) return false;
            if (dino.isAlliedTo(candidate)) return false;
            if (candidate instanceof Dinosaur d && (d.museum() || Objects.equals(dino.owner(), d.owner()))) return false;
            return canAttack(candidate, net.minecraft.world.entity.ai.targeting.TargetingConditions.DEFAULT);
        }

        @Override
        public void start() {
            dino.setTarget(chosen);
            super.start();
        }
    }

    @Override public boolean hurt(net.minecraft.world.damagesource.DamageSource source,float amount) {
        float adj=friendliness()<25?amount*1.5f:amount;
        boolean hit=super.hurt(source,species.id().equals("trilobite") && isAlive()?adj*.6f:adj);
        if(hit && !source.is(net.minecraft.world.damagesource.DamageTypes.THORNS) && source.getDirectEntity() instanceof LivingEntity attacker && species.id().equals("hallucigenia"))
            attacker.hurt(damageSources().thorns(this),2);
        return hit;
    }
    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }

    @Override
    protected void playStepSound(BlockPos pos, BlockState block) {
        // The animation plays the foot and ground together at contact.
    }

    private void playAnimationSound(SoundKeyframeEvent<Dinosaur> event) {
        if (!level().isClientSide || isSilent()) return;
        String[] fields = event.getKeyframeData().getSound().split("\\|");
        ResourceLocation id = ResourceLocation.parse(fields[0]);
        float volume = fields.length > 1 ? Float.parseFloat(fields[1]) : 1;
        float pitch = fields.length > 2 ? Float.parseFloat(fields[2]) : 1;
        String name = id.getPath();
        if (name.equals("breath") && volume <= 0.2f) {
            if (tickCount < nextBreathTick || isUnderWater()) return;
            nextBreathTick = tickCount + 62 + getRandom().nextInt(60);
        }
        if (name.startsWith("step_") || name.equals("hoof") || name.equals("paw")) {
            if (isInWater()) {
                id = DinoWorld.id("water_push");
            } else {
                if (!onGround()) return;
                BlockPos pos = getOnPos();
                var surface = level().getBlockState(pos).getSoundType();
                playLocal(surface.getStepSound(), volume * 0.22f, surface.getPitch());
            }
        }
        SoundEvent sound = BuiltInRegistries.SOUND_EVENT.get(id);
        if (sound != null) playLocal(sound, volume, pitch);
    }

    private void playLocal(SoundEvent sound, float volume, float pitch) {
        level().playLocalSound(getX(), getY(), getZ(), sound, getSoundSource(), volume, pitch, false);
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<Dinosaur>(this, "movement", 3, state -> {
            boolean moving=state.isMoving();
            String clip=entityData.get(REST);
            if(clip.isEmpty()){
                if(isInWater())clip=species.firstClip(isAggressive()?"swim_fast":"swim","swim","idle");
                else if(species.habitat().equals("flying") && !onGround())clip=species.firstClip(getDeltaMovement().y<-.05?"glide":"fly","fly");
                else if(moving)clip=species.firstClip(isAggressive()||isVehicle()?"run":"walk","walk","slither","idle");
                else clip="idle";
            }
            double nominal=species.movement().getOrDefault(clip,0d);
            double speed=Math.sqrt(Math.pow(getX()-xo,2)+Math.pow(getZ()-zo,2))*20;
            state.getController().setAnimationSpeed(moving && nominal>0?Math.clamp(speed/nominal,.35,2.75):1);
            return state.setAndContinue(loops.get(clip));
        }).setSoundKeyframeHandler(this::playAnimationSound));
        var action=new AnimationController<Dinosaur>(this,"action",1,state->PlayState.STOP)
                .setSoundKeyframeHandler(this::playAnimationSound);
        actions.forEach(action::triggerableAnim);
        controllers.add(action);
    }
}
