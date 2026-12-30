package com.dinoworldteam.dinoworld.gameplay;
import java.util.*;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.entity.EraEcology;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.ai.attributes.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.component.WrittenBookContent;
import net.minecraft.server.network.Filterable;
import net.minecraft.network.protocol.game.ClientboundOpenBookPacket;

public final class Care{
    public static int stat(Dinosaur d,String k){var n=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d);return n.contains(k)?n.getInt(k):100;}
    static void change(Dinosaur d,String key,int by){
        int next=Math.clamp(stat(d,key)+by,0,100);
        com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).putInt(key,next);
        if(key.equals("Hunger"))d.setHunger(next);
    }
    public static int friendliness(Dinosaur d){return d.friendliness();}
    public static void changeFriendliness(Dinosaur d,int by){d.setFriendliness(d.friendliness()+by);}
    public static boolean distressed(Dinosaur d){return Math.min(stat(d,"Hunger"),stat(d,"Thirst"))<40;}
    public static boolean asleep(Dinosaur d){return com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).getInt("Sedation")>0;}
    public static void tick(Dinosaur d){
        if(d.level().isClientSide || d.museum())return;
        var n=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d);
        int curHunger=stat(d,"Hunger");
        if(d.hunger()!=curHunger)d.setHunger(curHunger);
        if(asleep(d)){
            int remaining=n.getInt("Sedation")-1;n.putInt("Sedation",remaining);
            if(remaining==0){d.setNoAi(false);n.putInt("Torpor",0);d.restPose("");}
        }
        if(n.hasUUID("BondPlayer")){
            var player=((net.minecraft.server.level.ServerLevel)d.level()).getServer().getPlayerList().getPlayer(n.getUUID("BondPlayer"));
            if(!asleep(d)||stat(d,"Hunger")<60||stat(d,"Thirst")<60||player==null||player.level()!=d.level()||d.distanceToSqr(player)>144){
                n.remove("BondPlayer");if(player!=null)player.displayClientMessage(Component.translatable("msg.dinoworld.bond_failed"),true);
            }else if(n.getInt("BondTicks")<=1){n.remove("BondPlayer");finishTaming(d,player);}
            else n.putInt("BondTicks",n.getInt("BondTicks")-1);
        }
        var ownerId = d.owner();
        boolean needsUpdate = d.tickCount % DinoConfig.THIRST.get() == 0
                || d.tickCount % DinoConfig.HUNGER.get() == 0 || d.tickCount % 20 == 0;
        var owner = ownerId == null || !needsUpdate ? null : ((net.minecraft.server.level.ServerLevel)d.level())
                .getServer().getPlayerList().getPlayer(ownerId);
        boolean protectedPet = needsUpdate && ownerId != null && owner == null && DinoConfig.PROTECT.get();
        if (!protectedPet && d.tickCount % DinoConfig.HUNGER.get() == 0)
            change(d, "Hunger", -1);
        if (!protectedPet && d.tickCount % DinoConfig.THIRST.get() == 0) {
            int before = stat(d,"Thirst");
            change(d,"Thirst",d.sleeping() ? -1 : -2);
            int after = stat(d,"Thirst");
            if (owner != null && ((before>40 && after<=40) || (before>20 && after<=20)))
                owner.displayClientMessage(Component.translatable("msg.dinoworld.thirst_alert",d.getName(),after),false);
        }
        if(d.tickCount%200==0){
            if(!asleep(d))n.putInt("Torpor",Math.max(0,n.getInt("Torpor")-2));
            var id=DinoWorld.id("distress");boolean angry=distressed(d);
            for(var attr:List.of(Attributes.ATTACK_DAMAGE,Attributes.FOLLOW_RANGE)){
                var instance=d.getAttribute(attr);if(angry)instance.addOrUpdateTransientModifier(new AttributeModifier(id,.4,AttributeModifier.Operation.ADD_MULTIPLIED_BASE));else instance.removeModifier(id);
            }
        }
        if(!protectedPet && d.tickCount%400==0 && (stat(d,"Hunger")<25||stat(d,"Thirst")<25))changeFriendliness(d,-1);
        if(!protectedPet && d.tickCount%100==0 && friendliness(d)<15 && !asleep(d))d.hurt(d.damageSources().starve(),2.0f);
        if(!protectedPet && d.tickCount%20==0 && (stat(d,"Hunger")==0||stat(d,"Thirst")==0))d.hurt(d.damageSources().starve(),4);
        int schedule = d.tickCount + (d.level().getEntity(d.getId()) == d ? d.getId() : 0);
        if(schedule%40!=0 || d.isNoAi() || d.getTarget()!=null)return;
        if(stat(d,"Thirst")<75){
            if(d.seekingWater()) return;
            if(SeekWaterGoal.canDrink(d)){drink(d);return;}
            if (wildForager(d) && snowAt(d.level(),d.blockPosition()) && stat(d,"Thirst")<55) {
                change(d,"Thirst",16);
                d.perform("drink","eat");
                return;
            }
        }
        if (d.isVehicle()) return;
        if(stat(d,"Hunger")<80){
            var feeder=nearestFeeder(d);
            if(feeder.isPresent()){
                var p=feeder.get();
                if(d.distanceToSqr(p.getX()+.5,p.getY()+.5,p.getZ()+.5)<Math.pow(2+d.getBbWidth()/2,2)){
                    var l=(LabStorage)d.level().getBlockEntity(p);int gain=l.consumeFoodFor(d.species());if(gain>0){change(d,"Hunger",gain);changeFriendliness(d,gain>=45?8:4);d.perform("eat","eat_swallow");}
                    if(gain>0 && l.operator!=null && d.level().getPlayerByUUID(l.operator) instanceof ServerPlayer sp)Expansion.award(sp,"feed");
                } else d.getNavigation().moveTo(p.getX()+.5,p.getY()+1,p.getZ()+.5,1.12);
                return;
            }
            if(!d.species().predator()){
                var here=d.blockPosition();
                boolean marine=d.species().habitat().equals("aquatic");
                if (pasture(d,here,marine) || !marine && wildForager(d) && grazingFootprint(d)) {
                    change(d,"Hunger",6);
                    if (wildForager(d) && !marine) foodMoisture(d,6);
                    d.perform("eat",marine?"kelp_graze":"browse_high");
                } else if (schedule%160==0 && d.owner()==null && d.getNavigation().isDone()) {
                    BlockPos.findClosestMatch(here,6,2,pos -> pasture(d,pos,marine)).ifPresent(pos ->
                            d.getNavigation().moveTo(pos.getX()+.5,pos.getY(),pos.getZ()+.5,1.0));
                }
            }
        }
        if(friendliness(d)<20 && !asleep(d) && !d.isBaby() && !d.hasTerritory()){
            Player targetPlayer=null;
            if(d.owner()!=null){
                var op=d.level().getPlayerByUUID(d.owner());
                if(op!=null && op.level()==d.level() && d.distanceToSqr(op)<=256 && !op.isCreative() && !op.isSpectator())targetPlayer=op;
            }
            if(targetPlayer==null && d.getTarget()==null){
                var p=d.level().getNearestPlayer(d,12);
                if(p!=null && !p.isCreative() && !p.isSpectator())targetPlayer=p;
            }
            if(targetPlayer!=null){
                d.setTarget(targetPlayer);
                if(d.level() instanceof net.minecraft.server.level.ServerLevel sl)
                    sl.sendParticles(net.minecraft.core.particles.ParticleTypes.ANGRY_VILLAGER,d.getX(),d.getY()+d.getBbHeight()+0.2,d.getZ(),2,0.3,0.2,0.3,0.01);
            }
        }else if(distressed(d) && d.owner()==null && d.getTarget()==null && d.species().predator() && !d.isBaby() && !d.hasTerritory()){
            var p=d.level().getNearestPlayer(d,12);if(p!=null && !p.isCreative() && !p.isSpectator())d.setTarget(p);
        }else if(d.owner()!=null && (d.behaviorMode()==Dinosaur.BehaviorMode.FOLLOW || d.behaviorMode()==Dinosaur.BehaviorMode.GUARD) && d.getTarget()==null){
            var p=d.level().getPlayerByUUID(d.owner());if(p!=null && d.distanceToSqr(p)>25)d.getNavigation().moveTo(p,1.15);
        }
    }
    private static boolean wildForager(Dinosaur d) {
        return d.owner()==null && !d.museum() && !d.isLeashed() && EraEcology.inEra(d.level());
    }

    private static final net.minecraft.resources.ResourceKey<net.minecraft.world.level.biome.Biome> SNOW_STEPPE =
            net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.BIOME,DinoWorld.id("mammoth_steppe"));

    private static boolean snowAt(Level level, BlockPos pos) {
        return level.getBlockState(pos).is(Blocks.SNOW)
                || level.getBlockState(pos.below()).is(Blocks.SNOW_BLOCK);
    }

    private static final class Volcanic {
        static final net.minecraft.world.level.block.Block BASALT =
                net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(DinoWorld.id("volcanic_basalt"));
    }

    // Model pioneer lichens on exposed, cooler lower slopes without modifying old saves.
    private static boolean volcanicBrowse(Level level, BlockPos pos) {
        if (!(level instanceof net.minecraft.server.level.ServerLevel server)) return false;
        int seaLevel = server.getChunkSource().getGenerator().getSeaLevel();
        if (pos.getY()>seaLevel+16 || level.getHeight(
                net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                pos.getX(),pos.getZ())>pos.getY()) return false;
        var cursor=new BlockPos.MutableBlockPos();
        for (int dx=-1;dx<=1;dx++) for (int dz=-1;dz<=1;dz++) {
            cursor.setWithOffset(pos,dx,-1,dz);
            if(!level.isLoaded(cursor)) return false;
            var ground=level.getBlockState(cursor);
            if (ground.is(Blocks.MAGMA_BLOCK) || ground.getFluidState().is(FluidTags.LAVA)
                    || level.getFluidState(cursor.move(net.minecraft.core.Direction.UP)).is(FluidTags.LAVA)) return false;
        }
        return true;
    }

    public static boolean landPasture(Level level, BlockPos pos, boolean wild) {
        if (!level.isLoaded(pos) || !level.getBlockState(pos).getCollisionShape(level,pos).isEmpty()) return false;
        var below=level.getBlockState(pos.below());
        return below.is(Blocks.GRASS_BLOCK) || wild && (below.is(Blocks.PODZOL)
                || below.is(Blocks.MYCELIUM) || below.is(Blocks.MOSS_BLOCK)
                || snowAt(level,pos) && level.getBiome(pos).is(SNOW_STEPPE)
                || below.is(Volcanic.BASALT) && volcanicBrowse(level,pos));
    }

    private static void foodMoisture(Dinosaur d,int gain) {
        // Moist forage and fresh prey sustain wild animals, but water is needed to fill the bar.
        int deficit=75-stat(d,"Thirst");
        if (deficit>0) change(d,"Thirst",Math.min(deficit,gain));
    }

    public static void eatPrey(Dinosaur d, int gain) {
        feed(d,gain,false);
        if (wildForager(d)) foodMoisture(d,gain);
    }

    // On slopes the centre of a wide animal may hang over air while its feet rest on turf.
    // Only inspect columns intersecting the animal at foot height, never through a wall.
    private static boolean grazingFootprint(Dinosaur d) {
        if (!d.onGround()) return false;
        var bounds=d.getBoundingBox();
        var feet=d.blockPosition();
        var cursor=new BlockPos.MutableBlockPos();
        int x0=Math.max(feet.getX()-3,(int)Math.floor(bounds.minX+0.001));
        int x1=Math.min(feet.getX()+3,(int)Math.floor(bounds.maxX-0.001));
        int z0=Math.max(feet.getZ()-3,(int)Math.floor(bounds.minZ+0.001));
        int z1=Math.min(feet.getZ()+3,(int)Math.floor(bounds.maxZ-0.001));
        for (int x=x0;x<=x1;x++) for (int z=z0;z<=z1;z++) {
            if (x==feet.getX() && z==feet.getZ()) continue;
            cursor.set(x,feet.getY(),z);
            if (landPasture(d.level(),cursor,true)) return true;
        }
        return false;
    }

    private static boolean pasture(Dinosaur d,BlockPos pos,boolean marine) {
        if (!marine) return landPasture(d.level(),pos,wildForager(d));
        if (!d.level().isLoaded(pos)) return false;
        var state=d.level().getBlockState(pos);
        return state.is(net.minecraft.world.level.block.Blocks.KELP_PLANT)
                || state.is(net.minecraft.world.level.block.Blocks.KELP)
                || state.is(net.minecraft.world.level.block.Blocks.SEAGRASS)
                || state.is(net.minecraft.world.level.block.Blocks.TALL_SEAGRASS);
    }

    static void drink(Dinosaur d) {
        change(d,"Thirst",35);
        d.perform("drink","swim");
    }

    static boolean waterAt(Dinosaur d, BlockPos pos) {
        return d.level().isLoaded(pos) && (d.level().getFluidState(pos).is(FluidTags.WATER)
                || d.level().getBlockState(pos).is(net.minecraft.world.level.block.Blocks.WATER_CAULDRON));
    }

    // Only inspect block entities in loaded chunks. Never load a neighbour for animal AI.
    private static Optional<BlockPos> nearestFeeder(Dinosaur d) {
        int radius = DinoConfig.RADIUS.get();
        BlockPos origin = d.blockPosition(), nearest = null;
        double best = Double.MAX_VALUE;
        var chunks = ((net.minecraft.server.level.ServerLevel)d.level()).getChunkSource();
        for (int x=(origin.getX()-radius)>>4; x<=(origin.getX()+radius)>>4; x++) {
            for (int z=(origin.getZ()-radius)>>4; z<=(origin.getZ()+radius)>>4; z++) {
                var chunk = chunks.getChunkNow(x,z);
                if (chunk == null) continue;
                for (var block : chunk.getBlockEntities().values()) {
                    if (!(block instanceof LabStorage lab) || lab.isRemoved() || !"feeder".equals(lab.machineId())) continue;
                    BlockPos pos=lab.getBlockPos();
                    double distance = origin.distSqr(pos);
                    if (Math.abs(pos.getY()-origin.getY())>3 || Math.abs(pos.getX()-origin.getX())>radius
                            || Math.abs(pos.getZ()-origin.getZ())>radius || distance>=best || !lab.hasFoodFor(d.species())) continue;
                    nearest=pos;
                    best=distance;
                }
            }
        }
        return Optional.ofNullable(nearest);
    }

    public static int tier(Dinosaur d){return d.species().hybrid()!=null?3:d.species().predator() && d.species().maxHealth()>=60?2:1;}
    public static void dart(Dinosaur d,boolean apex){
        if(d.museum() || d.owner()!=null || tier(d)==3&&!apex || asleep(d))return;
        var n=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d);int score=n.getInt("Torpor")+(apex?45:24);n.putInt("Torpor",score);
        if(score>=(tier(d)==3?165:80)){n.putInt("Sedation",1200);d.getNavigation().stop();d.setTarget(null);d.setNoAi(true);d.restPose("sleep");}
    }
    public static boolean tame(Dinosaur d,Player p,ItemStack stack){
        String need=switch(tier(d)){case 1->"basic_taming_treat";case 2->Expansion.ice(d.species())?"glacial_taming_treat":"amber_taming_treat";default->"apex_taming_treat";};
        if(!stack.is(Expansion.item(need)))return false;
        if(p instanceof ServerPlayer sp && d.owner()==null && !d.museum()){
            if(tier(d)>1&&!asleep(d) || tier(d)==3 && (stat(d,"Hunger")<60 || stat(d,"Thirst")<60)){
                p.displayClientMessage(Component.translatable("msg.dinoworld.tame_conditions"),true);return true;
            }
            if(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).hasUUID("BondPlayer"))return true;
            stack.consume(1,p);
            if(tier(d)==3){com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).putUUID("BondPlayer",sp.getUUID());com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).putInt("BondTicks",200);sp.displayClientMessage(Component.translatable("msg.dinoworld.bond"),true);}
            else finishTaming(d,sp);
        }
        return true;
    }
    private static void finishTaming(Dinosaur d,ServerPlayer sp){
            d.bond(sp);com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).putInt("Sedation",0);com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).putInt("Torpor",0);d.setNoAi(false);d.restPose("");d.setTarget(null);
            if(tier(d)>1 || d.species().diet().equals("herbivore"))Expansion.award(sp,tier(d)==3?"tame_hybrid":tier(d)==2?"tame_predator":"tame_grazer");
            var data=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(sp);var saved=data.getCompound(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG);saved.putBoolean("dw_tamed_"+d.species().id(),true);data.put(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG,saved);
            WildVariantsAndScanner.recordDiscovery(sp,d.species().id());
            if(List.of("t_rex","triceratops","velociraptor").stream().allMatch(k->saved.getBoolean("dw_tamed_"+k)))Expansion.award(sp,"classic_three");
    }
    public static void feed(Dinosaur d,int nutrition,boolean water){
        if(water){change(d,"Thirst",40);changeFriendliness(d,4);}
        else{change(d,"Hunger",nutrition);changeFriendliness(d,nutrition>=45?15:8);}
    }
    private static String bar(int value){int n=value/10;return "■".repeat(n)+"□".repeat(10-n)+" "+value;}
    public static void scan(Dinosaur d,ServerPlayer p,InteractionHand hand){
        WildVariantsAndScanner.recordDiscovery(p,d.species().id());
        var n=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(p).getCompound(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG);
        var state=Component.translatable(d.behaviorMode().langKey());
        var owner=d.owner()==null?Component.translatable("scan.dinoworld.wild"):Component.literal(p.server.getProfileCache().get(d.owner()).map(com.mojang.authlib.GameProfile::getName).orElse(d.owner().toString()));
        var page=Component.translatable("scan.dinoworld.status",d.getName(),owner,Component.translatable("scan.dinoworld."+(d.female()?"female":"male")),Component.translatable("scan.dinoworld."+(d.isBaby()?"young":"adult")),(int)d.getHealth(),(int)d.getMaxHealth(),state,Component.translatable("scan.dinoworld."+(d.owner()==null?"wild":"owned")));
        var needs=Component.translatable("scan.dinoworld.needs",bar(stat(d,"Hunger")),bar(stat(d,"Thirst")),bar(friendliness(d)),d.growth()+"%",com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).getInt("Torpor"),Component.translatable("scan.dinoworld."+(distressed(d)?"angry":"calm")),Component.translatable("scan.dinoworld."+d.species().diet()));
        var profile=n.getBoolean("dw_lore_"+d.species().id())?Component.translatable("lore.dinoworld."+d.species().id()):Component.translatable("scan.dinoworld.locked");
        int tierNum=tier(d);
        String treatId=switch(tierNum){case 1->"basic_taming_treat";case 2->Expansion.ice(d.species())?"glacial_taming_treat":"amber_taming_treat";default->"apex_taming_treat";};
        Component rifleComp=switch(tierNum){case 1->Component.translatable("scan.dinoworld.no_rifle");case 2->Component.translatable("item.dinoworld.basic_tranq_rifle");default->Component.translatable("item.dinoworld.apex_tranq_rifle");};
        int curTorpor=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).getInt("Torpor");
        int needTorpor=tierNum==1?0:tierNum==2?80:165;
        int perDart=tierNum==3?45:24;
        int shotsLeft=tierNum==1?0:Math.max(0,(int)Math.ceil((needTorpor-curTorpor)/(double)perDart));
        String rationId=(d.species().group().equals("ArthropodLandAI")||d.species().id().equals("meganeura"))?"insect_ration"
                :switch(d.species().diet()){case "herbivore"->"herbivore_ration";case "piscivore"->"fish_ration";default->"carnivore_ration";};
        var taming=Component.translatable("scan.dinoworld.taming_guide",tierNum,Component.translatable("item.dinoworld."+treatId),rifleComp,shotsLeft,Component.translatable("item.dinoworld."+rationId));
        var stack=p.getItemInHand(hand);stack.set(DataComponents.WRITTEN_BOOK_CONTENT,new WrittenBookContent(Filterable.passThrough("Dinopedia"),"DinoWorld",0,List.of(Filterable.passThrough(page),Filterable.passThrough(needs),Filterable.passThrough(profile),Filterable.passThrough(taming)),true));
        p.containerMenu.broadcastChanges();p.connection.send(new ClientboundOpenBookPacket(hand));Expansion.award(p,"scan");
    }
}
