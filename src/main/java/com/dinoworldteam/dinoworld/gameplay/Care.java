package com.dinoworldteam.dinoworld.gameplay;
import java.util.*;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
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
    public static int stat(Dinosaur d,String k){var n=d.getPersistentData();return n.contains(k)?n.getInt(k):100;}
    static void change(Dinosaur d,String key,int by){
        int next=Math.clamp(stat(d,key)+by,0,100);
        d.getPersistentData().putInt(key,next);
        if(key.equals("Hunger"))d.setHunger(next);
    }
    public static int friendliness(Dinosaur d){return d.friendliness();}
    public static void changeFriendliness(Dinosaur d,int by){d.setFriendliness(d.friendliness()+by);}
    public static boolean distressed(Dinosaur d){return Math.min(stat(d,"Hunger"),stat(d,"Thirst"))<40;}
    public static boolean asleep(Dinosaur d){return d.getPersistentData().getInt("Sedation")>0;}
    public static void tick(Dinosaur d){
        if(d.level().isClientSide || d.museum())return;
        var n=d.getPersistentData();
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
        if(d.tickCount%200==0){
            change(d,"Hunger",-1);change(d,"Thirst",-2);
            if(!asleep(d))n.putInt("Torpor",Math.max(0,n.getInt("Torpor")-2));
            var id=DinoWorld.id("distress");boolean angry=distressed(d);
            for(var attr:List.of(Attributes.ATTACK_DAMAGE,Attributes.FOLLOW_RANGE)){
                var instance=d.getAttribute(attr);if(angry)instance.addOrUpdateTransientModifier(new AttributeModifier(id,.4,AttributeModifier.Operation.ADD_MULTIPLIED_BASE));else instance.removeModifier(id);
            }
        }
        if(d.tickCount%400==0 && (stat(d,"Hunger")<25||stat(d,"Thirst")<25))changeFriendliness(d,-1);
        if(d.tickCount%100==0 && friendliness(d)<15 && !asleep(d))d.hurt(d.damageSources().starve(),2.0f);
        if(d.tickCount%20==0 && (stat(d,"Hunger")==0||stat(d,"Thirst")==0))d.hurt(d.damageSources().starve(),4);
        if(d.tickCount%40!=0 || d.isNoAi() || d.isVehicle())return;
        if(stat(d,"Thirst")<75){
            if(d.isInWater() || BlockPos.findClosestMatch(d.blockPosition(),1,1,p->d.level().getFluidState(p).is(FluidTags.WATER)).isPresent()){
                change(d,"Thirst",35);d.perform("drink","swim");return;
            }
            if(d.tickCount%120==0){
                var water=BlockPos.findClosestMatch(d.blockPosition(),10,3,p->d.level().getFluidState(p).is(FluidTags.WATER));
                if(water.isPresent()){var p=water.get();d.getNavigation().moveTo(p.getX()+.5,p.getY()+1,p.getZ()+.5,1.12);return;}
            }
        }
        if(stat(d,"Hunger")<80){
            var feeder=BlockPos.findClosestMatch(d.blockPosition(),Expansion.CONFIG.feederRadius(),3,p->d.level().getBlockEntity(p) instanceof LabStorage l && l.getBlockState().getBlock() instanceof LabBlock b && b.name.equals("feeder") && l.hasFoodFor(d.species()));
            if(feeder.isPresent()){
                var p=feeder.get();
                if(d.distanceToSqr(p.getX()+.5,p.getY()+.5,p.getZ()+.5)<Math.pow(2+d.getBbWidth()/2,2)){
                    var l=(LabStorage)d.level().getBlockEntity(p);int gain=l.consumeFoodFor(d.species());if(gain>0){change(d,"Hunger",gain);changeFriendliness(d,gain>=45?8:4);d.perform("eat","eat_swallow");}
                    if(gain>0 && l.operator!=null && d.level().getPlayerByUUID(l.operator) instanceof ServerPlayer sp)Expansion.award(sp,"feed");
                } else d.getNavigation().moveTo(p.getX()+.5,p.getY()+1,p.getZ()+.5,1.12);
                return;
            }
            if(!d.species().predator() && d.level().getBlockState(d.blockPosition().below()).is(net.minecraft.world.level.block.Blocks.GRASS_BLOCK)){
                change(d,"Hunger",6);d.perform("eat","browse_high");
            }
        }
        if(friendliness(d)<20 && !asleep(d)){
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
        }else if(distressed(d) && d.owner()==null && d.getTarget()==null){
            var p=d.level().getNearestPlayer(d,12);if(p!=null && !p.isCreative() && !p.isSpectator())d.setTarget(p);
        }else if(d.owner()!=null && n.getBoolean("Following") && d.getTarget()==null){
            var p=d.level().getPlayerByUUID(d.owner());if(p!=null && d.distanceToSqr(p)>25)d.getNavigation().moveTo(p,1.15);
        }
    }
    public static int tier(Dinosaur d){return d.species().hybrid()!=null?3:d.species().predator() && d.species().maxHealth()>=60?2:1;}
    public static void dart(Dinosaur d,boolean apex){
        if(d.museum() || d.owner()!=null || tier(d)==3&&!apex || asleep(d))return;
        var n=d.getPersistentData();int score=n.getInt("Torpor")+(apex?45:24);n.putInt("Torpor",score);
        if(score>=(tier(d)==3?165:80)){n.putInt("Sedation",1200);d.getNavigation().stop();d.setTarget(null);d.setNoAi(true);d.restPose("sleep");}
    }
    public static boolean tame(Dinosaur d,Player p,ItemStack stack){
        String need=switch(tier(d)){case 1->"basic_taming_treat";case 2->Expansion.ice(d.species())?"glacial_taming_treat":"amber_taming_treat";default->"apex_taming_treat";};
        if(!stack.is(Expansion.item(need)))return false;
        if(p instanceof ServerPlayer sp && d.owner()==null && !d.museum()){
            if(tier(d)>1&&!asleep(d) || tier(d)==3 && (stat(d,"Hunger")<60 || stat(d,"Thirst")<60)){
                p.displayClientMessage(Component.translatable("msg.dinoworld.tame_conditions"),true);return true;
            }
            if(d.getPersistentData().hasUUID("BondPlayer"))return true;
            stack.consume(1,p);
            if(tier(d)==3){d.getPersistentData().putUUID("BondPlayer",sp.getUUID());d.getPersistentData().putInt("BondTicks",200);sp.displayClientMessage(Component.translatable("msg.dinoworld.bond"),true);}
            else finishTaming(d,sp);
        }
        return true;
    }
    private static void finishTaming(Dinosaur d,ServerPlayer sp){
            d.bond(sp);d.getPersistentData().putInt("Sedation",0);d.getPersistentData().putInt("Torpor",0);d.setNoAi(false);d.restPose("");d.setTarget(null);
            if(tier(d)>1 || d.species().diet().equals("herbivore"))Expansion.award(sp,tier(d)==3?"tame_hybrid":tier(d)==2?"tame_predator":"tame_grazer");
            var data=sp.getPersistentData();var saved=data.getCompound(Player.PERSISTED_NBT_TAG);saved.putBoolean("dw_tamed_"+d.species().id(),true);data.put(Player.PERSISTED_NBT_TAG,saved);
            if(List.of("t_rex","triceratops","velociraptor").stream().allMatch(k->saved.getBoolean("dw_tamed_"+k)))Expansion.award(sp,"classic_three");
    }
    public static void feed(Dinosaur d,int nutrition,boolean water){
        if(water){change(d,"Thirst",40);changeFriendliness(d,4);}
        else{change(d,"Hunger",nutrition);changeFriendliness(d,nutrition>=45?15:8);}
    }
    private static String bar(int value){int n=value/10;return "■".repeat(n)+"□".repeat(10-n)+" "+value;}
    public static void scan(Dinosaur d,ServerPlayer p,InteractionHand hand){
        var n=p.getPersistentData().getCompound(Player.PERSISTED_NBT_TAG);
        var state=Component.translatable("scan.dinoworld."+ (d.sitting()?"stay":d.getPersistentData().getBoolean("Following")?"follow":"free"));
        var owner=d.owner()==null?Component.translatable("scan.dinoworld.wild"):Component.literal(p.server.getProfileCache().get(d.owner()).map(com.mojang.authlib.GameProfile::getName).orElse(d.owner().toString()));
        var page=Component.translatable("scan.dinoworld.status",d.getName(),owner,Component.translatable("scan.dinoworld."+(d.female()?"female":"male")),Component.translatable("scan.dinoworld."+(d.isBaby()?"young":"adult")),(int)d.getHealth(),(int)d.getMaxHealth(),state,Component.translatable("scan.dinoworld."+(d.owner()==null?"wild":"owned")));
        var needs=Component.translatable("scan.dinoworld.needs",bar(stat(d,"Hunger")),bar(stat(d,"Thirst")),bar(friendliness(d)),d.growth()+"%",d.getPersistentData().getInt("Torpor"),Component.translatable("scan.dinoworld."+(distressed(d)?"angry":"calm")),Component.translatable("scan.dinoworld."+d.species().diet()));
        var profile=n.getBoolean("dw_lore_"+d.species().id())?Component.translatable("lore.dinoworld."+d.species().id()):Component.translatable("scan.dinoworld.locked");
        int tierNum=tier(d);
        String treatId=switch(tierNum){case 1->"basic_taming_treat";case 2->Expansion.ice(d.species())?"glacial_taming_treat":"amber_taming_treat";default->"apex_taming_treat";};
        Component rifleComp=switch(tierNum){case 1->Component.translatable("scan.dinoworld.no_rifle");case 2->Component.translatable("item.dinoworld.basic_tranq_rifle");default->Component.translatable("item.dinoworld.apex_tranq_rifle");};
        int curTorpor=d.getPersistentData().getInt("Torpor");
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
