package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.*;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.*;
import net.minecraft.core.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.*;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;

public class WildlifeGameTests implements FabricGameTest {
    private static DinoRegistry.Entry entry(String id) {
        return DinoRegistry.ENTRIES.stream().filter(e->e.species().id().equals(id)).findFirst().orElseThrow();
    }

    // Only chunks intersecting the 3x3 template are guaranteed to tick entities.
    // Keep the entire swimming area and the mammoth walking lane in one such chunk.
    private static BlockPos habitatCenter(GameTestHelper t, int height) {
        var anchor=t.absolutePos(new BlockPos(1,height,1));
        return new ChunkPos(anchor).getMiddleBlockPosition(anchor.getY());
    }

    private static Dinosaur animal(GameTestHelper t,String id,BlockPos pos,boolean female) {
        Dinosaur d=entry(id).type().get().create(t.getLevel());
        var tag=d.saveWithoutId(new CompoundTag());
        tag.putInt("Appearance",female?1:0);
        d.load(tag);
        d.setPos(Vec3.atBottomCenterOf(pos));
        d.setHealth(d.getMaxHealth());
        t.getLevel().addFreshEntity(d);
        return d;
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void recoveryPrioritizesPrey(GameTestHelper t) {
        t.assertTrue(EraEcology.quota(0,0,0)==0 && EraEcology.quota(16,0,0)==3
                && EraEcology.quota(16,12,4)==0 && EraEcology.quota(16,16,0)==1
                && EraEcology.quota(16,48,0)==0,"Recovery quota");
        var grazer=entry("protoceratops").species();
        var hunter=entry("t_rex").species();
        t.assertTrue(EraEcology.eligible(grazer,0,0,16) && !EraEcology.eligible(hunter,0,0,16),"Empty habitat needs grazers");
        t.assertTrue(EraEcology.eligible(hunter,6,1,16) && !EraEcology.eligible(hunter,5,1,16),"Hunter share");
        t.assertTrue(!EraEcology.eligible(entry("indoraptor").species(),20,0,16)
                && !EraEcology.eligible(entry("mosasaurus").species(),20,0,16),"Recovery included excluded species");
        t.assertTrue(!EraEcology.eligible(entry("pteranodon").species(),18,0,16)
                && !EraEcology.eligible(grazer,16,0,16) && EraEcology.eligible(hunter,16,0,16)
                && EraEcology.quota(16,16,3)==0, "Overfull recovery admitted wrong diet");
        var level=t.getLevel();
        var site=t.absolutePos(new BlockPos(1,74,1));
        var saved=level.getBlockState(site.below());
        try {
            level.setBlock(site.below(),Blocks.STONE.defaultBlockState(),2);
            t.assertTrue(!EraEcology.suitableGround(level,site,grazer),"Herd recovery on barren rock");
            level.setBlock(site.below(),Blocks.MAGMA_BLOCK.defaultBlockState(),2);
            t.assertTrue(!EraEcology.suitableGround(level,site,hunter),"Hunter recovery on magma");
            level.setBlock(site.below(),Blocks.GRASS_BLOCK.defaultBlockState(),2);
            t.assertTrue(EraEcology.suitableGround(level,site,grazer),"Recovery refused pasture");
        } finally {
            level.setBlock(site.below(),saved,2);
        }
        var keeper=t.makeMockPlayer(GameType.SURVIVAL);
        t.assertTrue(!EraEcology.inEra(level) && EraEcology.outsideRefuge(level,40*40),"Overworld changed");
        for (var key:List.of("dinosaur_era","ice_age_era")) {
            var era=level.getServer().getLevel(net.minecraft.resources.ResourceKey.create(
                    net.minecraft.core.registries.Registries.DIMENSION,DinoWorld.id(key)));
            var wild=entry("velociraptor").type().get().create(era);
            com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(wild).putInt("Thirst",65);
            Care.eatPrey(wild,35);
            t.assertTrue(Care.stat(wild,"Thirst")==75,"Wild dietary moisture cap");
            wild.bond(keeper);
            com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(wild).putInt("Thirst",45);
            Care.eatPrey(wild,35);
            t.assertTrue(Care.stat(wild,"Thirst")==45,"Tamed pet bypassed water care");
            t.assertTrue(era!=null && !EraEcology.outsideRefuge(era,48*48)
                    && EraEcology.outsideRefuge(era,49*49),"Era despawn threshold");
        }
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void volcanicForage(GameTestHelper t) {
        var level=t.getLevel();
        // Match the generator that supplies the ground being tested, including flat worlds.
        int seaLevel=level.getChunkSource().getGenerator().getSeaLevel();
        var low=t.absolutePos(new BlockPos(1,1,1)).atY(seaLevel+8);
        var high=low.offset(3,24,0);
        var grazer=entry("protoceratops").species();
        var basalt=BuiltInRegistries.BLOCK.get(DinoWorld.id("volcanic_basalt")).defaultBlockState();
        var positions=List.of(low.below(),low.east().below(),low.above(2),high.below());
        var saved=positions.stream().map(level::getBlockState).toList();
        try {
            level.setBlock(low.below(),basalt,2);
            level.setBlock(high.below(),basalt,2);
            t.assertTrue(EraEcology.suitableGround(level,low,grazer),"No forage on cool volcanic slope");
            t.assertTrue(!Care.landPasture(level,low,false),"Owned animals bypassed care");
            t.assertTrue(!EraEcology.suitableGround(level,high,grazer),"Crater rim admitted grazers");
            level.setBlock(low.above(2),Blocks.STONE.defaultBlockState(),2);
            t.assertTrue(!Care.landPasture(level,low,true),"Underground basalt admitted grazers");
            level.setBlock(low.above(2),Blocks.AIR.defaultBlockState(),2);
            level.setBlock(low.east().below(),Blocks.MAGMA_BLOCK.defaultBlockState(),2);
            t.assertTrue(!EraEcology.suitableGround(level,low,grazer),"Grazing next to magma");
            level.setBlock(low.east().below(),Blocks.LAVA.defaultBlockState(),2);
            t.assertTrue(!EraEcology.suitableGround(level,low,grazer),"Grazing next to lava");
        } finally {
            for(int i=0;i<positions.size();i++) level.setBlock(positions.get(i),saved.get(i),2);
        }
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void eraFoodWeb(GameTestHelper t) {
        var biomes=t.getLevel().registryAccess().registryOrThrow(net.minecraft.core.registries.Registries.BIOME);
        for (String name:List.of("cycad_lowlands","fern_forest","mammoth_steppe","glacial_taiga",
                "ice_valley","paleo_marsh","fossil_river","volcanic_highlands")) {
            var table=biomes.get(DinoWorld.id(name)).getMobSettings()
                    .getMobs(net.minecraft.world.entity.MobCategory.CREATURE).unwrap();
            int herb=0, hunters=0;
            for (var row:table) {
                var id=BuiltInRegistries.ENTITY_TYPE.getKey(row.type);
                if (!id.getNamespace().equals("dinoworld")) continue;
                var species=entry(id.getPath()).species();
                t.assertTrue(species.hybrid()==null && row.minCount>0 && row.minCount<=row.maxCount,"Invalid spawn "+id);
                int score=row.getWeight().asInt()*(row.minCount+row.maxCount);
                if (species.predator()) hunters+=score;
                else herb+=score;
                if (WildlifeProfiles.DATA.territories().containsKey(species.id()))
                    t.assertTrue(row.maxCount==1,"Territorial group "+id);
            }
            t.assertTrue(herb>0 && hunters>0 && herb>=hunters,"Insufficient prey weight in "+name);
        }
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void herdResumesGrazingAfterCombat(GameTestHelper t) {
        var p=t.absolutePos(new BlockPos(1,62,1));
        var world=t.getLevel();
        world.setBlockAndUpdate(p.below(),Blocks.GRASS_BLOCK.defaultBlockState());
        var guard=animal(t,"triceratops",p,false);
        var hunter=animal(t,"velociraptor",p.east(3),false);
        var calf=animal(t,"triceratops",p.south(2),true);
        calf.hatch();
        hunter.setHunger(60);
        hunter.wildlife.decide(world);
        t.assertTrue(hunter.getTarget()!=calf,"Hunter ignored a nearby guardian");
        // An alert sets a vanilla target directly, outside the predator decision loop.
        guard.setTarget(hunter);
        hunter.discard();
        guard.setHunger(50);
        guard.tickCount=80-Math.floorMod(guard.getId(),40);
        guard.wildlife.tick(world);
        Care.tick(guard);
        t.assertTrue(guard.getTarget()==null && guard.hunger()>50,"Stale target prevented grazing");
        guard.discard();
        calf.discard();
        world.removeBlock(p.below(),false);
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty",timeoutTicks=400)
    public void largeAnimalDrinksFromBank(GameTestHelper t) {
        var world=t.getLevel();
        var center=habitatCenter(t,35);
        var min=center.offset(-8,-2,-4);
        var max=center.offset(8,3,4);
        for (var p:BlockPos.betweenClosed(min,max)) {
            boolean wall=Math.abs(p.getX()-center.getX())==8 || Math.abs(p.getZ()-center.getZ())==4;
            if (wall || p.getY()<center.getY()) world.setBlock(p,Blocks.STONE.defaultBlockState(),2);
        }
        for (int z=-2;z<=2;z++) world.setBlockAndUpdate(center.offset(-3,-1,z),Blocks.WATER.defaultBlockState());
        var mammoth=animal(t,"woolly_mammoth",center.offset(6,0,2),false);
        mammoth.bond(t.makeMockPlayer(GameType.SURVIVAL));
        com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(mammoth).putInt("Thirst",39);
        t.runAfterDelay(300,()->{
            t.assertTrue(mammoth.isAlive() && Care.stat(mammoth,"Thirst")>=70,
                    "Mammoth failed to approach a narrow pool from the bank");
            mammoth.discard();
            for (var p:BlockPos.betweenClosed(min,max)) world.setBlock(p,Blocks.AIR.defaultBlockState(),2);
            t.succeed();
        });
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void packStopsWhenPreyIsProtected(GameTestHelper t) {
        var p=t.absolutePos(new BlockPos(1,46,1));
        var hunter=animal(t,"velociraptor",p,false);
        var prey=animal(t,"dodo",p.south(5),true);
        hunter.setHunger(35);
        hunter.wildlife.decide(t.getLevel());
        t.assertTrue(hunter.getTarget()==prey,"Hunt did not start");
        prey.bond(t.makeMockPlayer(GameType.SURVIVAL));
        hunter.wildlife.tick(t.getLevel());
        t.assertTrue(hunter.getTarget()==null,"Hunter pursued a newly tamed animal");
        hunter.discard();
        prey.discard();
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void packHuntAndSharing(GameTestHelper t) {
        var p=t.absolutePos(new BlockPos(1,12,1));
        var a=animal(t,"velociraptor",p,false);
        var b=animal(t,"velociraptor",p.east(2),true);
        var c=animal(t,"velociraptor",p.west(2),true);
        var prey=animal(t,"dodo",p.south(6),true);
        var pet=animal(t,"dodo",p.south(2),true);
        pet.bond(t.makeMockPlayer(GameType.SURVIVAL));
        a.wildlife.decide(t.getLevel());
        t.assertTrue(a.getTarget()==null,"Full pack hunted");
        for (var d:List.of(a,b,c)) d.setHunger(38);
        a.wildlife.decide(t.getLevel());
        t.assertTrue(a.getTarget()==prey && b.getTarget()==prey && c.getTarget()==prey,"Pack chose wrong prey");
        t.assertTrue(b.wildlife.flank*c.wildlife.flank==-1,"Hunters did not split");
        var nearby=animal(t,"velociraptor",p.south(3),true);
        nearby.setHunger(75);
        a.wildlife.shareMeal(prey);
        t.assertTrue(nearby.hunger()==93,"Nearby packmate missed leftovers");
        nearby.discard();
        t.assertTrue(b.hunger()==56 && c.hunger()==56 && b.getTarget()==null && c.getTarget()==null,"Shared meal");
        for (var d:List.of(a,b,c,pet,prey)) d.discard();
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void calfAndGuard(GameTestHelper t) {
        var p=t.absolutePos(new BlockPos(1,26,1));
        var guard=animal(t,"triceratops",p,false);
        var calf=animal(t,"triceratops",p.south(9),true);
        calf.hatch();
        calf.wildlife.decide(t.getLevel());
        t.assertTrue(calf.wildlife.leader(List.of(calf,guard))==guard && calf.wildlife.destination!=null,"Calf failed to follow");
        var rex=animal(t,"t_rex",p.south(5),false);
        rex.setTarget(calf);
        guard.wildlife.decide(t.getLevel());
        t.assertTrue(guard.getTarget()==rex && calf.getTarget()==null,"Calf protection");
        guard.discard();calf.discard();rex.discard();
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void territorialReturn(GameTestHelper t) {
        var p=t.absolutePos(new BlockPos(1,40,1));
        var rex=animal(t,"t_rex",p,false);
        t.assertTrue(rex.wildlife.home().equals(p),"Wrong territory");
        rex.setPos(Vec3.atBottomCenterOf(p.east(35)));
        var rival=animal(t,"allosaurus",p.east(36),false);
        rex.setTarget(rival);
        rex.wildlife.tick(t.getLevel());
        t.assertTrue(rex.getTarget()==null,"Retaliation crossed territory boundary");
        rival.discard();
        var saved=rex.saveWithoutId(new CompoundTag());
        rex.load(saved);
        rex.wildlife.decide(t.getLevel());
        t.assertTrue(!rex.wildlife.withinRange(rex) && Vec3.atBottomCenterOf(p).equals(rex.wildlife.destination),"Lost home after reload");
        rex.discard();
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void ownedBroodAndPersistence(GameTestHelper t) {
        var world=t.getLevel();
        var pos=t.absolutePos(new BlockPos(1,54,1));
        var pair=List.of(animal(t,"triceratops",pos.east(3),true),animal(t,"triceratops",pos.west(3),false));
        var owner=t.makeMockPlayer(GameType.SURVIVAL);
        owner.setShiftKeyDown(true);
        var state=BuiltInRegistries.BLOCK.get(DinoWorld.id("brood_nest")).defaultBlockState();
        world.setBlockAndUpdate(pos,state);
        state.getBlock().setPlacedBy(world,pos,state,owner,new ItemStack(state.getBlock()));
        var nest=(BroodNest.Contents)world.getBlockEntity(pos);
        var mother=pair.getFirst();
        for(var d:pair) d.bond(owner);
        t.assertTrue(!WildlifeBreeding.pair(world,mother),"Bred without rations");
        for(var d:pair) {
            owner.setItemInHand(InteractionHand.MAIN_HAND,new ItemStack(Expansion.item("herbivore_ration"),2));
            owner.interactOn(d,InteractionHand.MAIN_HAND);
            t.assertTrue(owner.getMainHandItem().getCount()==1 && com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).getLong(WildlifeBreeding.READY)>world.getGameTime(),"Ration interaction");
        }
        com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(mother).putInt("Thirst",40);
        t.assertTrue(!WildlifeBreeding.pair(world,mother),"Thirsty parent bred");
        com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(mother).putInt("Thirst",90);
        t.assertTrue(WildlifeBreeding.pair(world,mother),"No clutch");
        var data=nest.saveWithoutMetadata(world.registryAccess());
        var copy=ExplorationSites.BROOD.get().create(pos,world.getBlockState(pos));
        copy.loadWithComponents(data,world.registryAccess());
        t.assertTrue(copy.incubatingFor(mother) && copy.incubatingFor(pair.getLast()),"Parents lost");
        var hit=new BlockHitResult(Vec3.atCenterOf(pos),Direction.UP,pos,false);
        world.getBlockState(pos).useWithoutItem(world,t.makeMockPlayer(GameType.SURVIVAL),hit);
        t.assertTrue(nest.incubatingFor(mother),"Stranger took egg");
        world.getBlockState(pos).useWithoutItem(world,owner,hit);
        world.getBlockState(pos).useWithoutItem(world,owner,hit);
        t.assertTrue(owner.getInventory().countItem(entry("triceratops").naturalEgg().get())==1
                && nest.available(owner.getUUID(),false),"Egg missing or duplicated");
        for (var d:pair) {
            t.assertTrue(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).getLong(WildlifeBreeding.REST)>world.getGameTime(),"Cooldown missing");
            com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).putLong(WildlifeBreeding.READY,world.getGameTime()+100);
        }
        t.assertTrue(!WildlifeBreeding.pair(world,mother),"Cooldown bypass");
        pair.forEach(Dinosaur::discard);
        world.removeBlock(pos,false);
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void wildNestAndEmbryo(GameTestHelper t) {
        var world=t.getLevel();
        var p=t.absolutePos(new BlockPos(1,67,1));
        var mother=animal(t,"woolly_mammoth",p,true);
        var father=animal(t,"woolly_mammoth",p.east(5),false);
        mother.tickCount=father.tickCount=640;
        var ground=p.west(3).below();
        world.setBlockAndUpdate(ground,Blocks.GRASS_BLOCK.defaultBlockState());
        t.assertTrue(WildlifeBreeding.pair(world,mother),"Wild pair did not nest");
        var nest=WildlifeBreeding.guardedNest(mother);
        t.assertTrue(ground.above().equals(nest) && nest.equals(WildlifeBreeding.guardedNest(father)),"Unprotected nest");
        var player=t.makeMockPlayer(GameType.SURVIVAL);
        player.setPos(Vec3.atCenterOf(nest));
        world.getBlockState(nest).useWithoutItem(world,player,new BlockHitResult(player.position(),Direction.UP,nest,false));
        t.assertTrue(player.getInventory().countItem(entry("woolly_mammoth").embryo().get())==1,"Wrong mammal embryo");
        t.assertTrue(world.isEmptyBlock(nest) && mother.getTarget()==player && WildlifeBreeding.guardedNest(father)==null,"Wild nest collection");
        mother.discard();father.discard();
        world.removeBlock(ground,false);
        t.succeed();
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty",timeoutTicks=100)
    public void aquaticPairThroughTicks(GameTestHelper t) {
        var world=t.getLevel();
        var pos=habitatCenter(t,19);
        t.assertTrue(world.isPositionEntityTicking(pos.west(2)) && world.isPositionEntityTicking(pos.east(2)),
                "Both sturgeon must spawn in entity-ticking chunks");
        var owner=t.makeMockPlayer(GameType.SURVIVAL);
        var min=pos.offset(-4,-1,-2);
        var max=pos.offset(4,1,2);
        for (var p:BlockPos.betweenClosed(min,max)) {
            boolean wall=Math.abs(p.getX()-pos.getX())==4 || Math.abs(p.getZ()-pos.getZ())==2 || p.getY()<pos.getY();
            world.setBlockAndUpdate(p,wall?Blocks.GLASS.defaultBlockState():Blocks.WATER.defaultBlockState());
        }
        var state=BuiltInRegistries.BLOCK.get(DinoWorld.id("brood_nest")).defaultBlockState()
                .setValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.WATERLOGGED,true);
        world.setBlockAndUpdate(pos,state);
        state.getBlock().setPlacedBy(world,pos,state,owner,new ItemStack(state.getBlock()));
        var nest=(BroodNest.Contents)world.getBlockEntity(pos);
        t.assertTrue(!nest.available(owner.getUUID(),false) && nest.available(owner.getUUID(),true),"Wrong habitat");
        var female=animal(t,"sturgeon",pos.east(2),true);
        var male=animal(t,"sturgeon",pos.west(2),false);
        for(var d:List.of(female,male)) {
            d.bond(owner);
            d.setPersistenceRequired();
            com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d).putLong(WildlifeBreeding.READY,world.getGameTime()+200);
        }
        t.runAfterDelay(45,()->{
            t.assertTrue(nest.incubatingFor(female) && nest.incubatingFor(male),"Aquatic tick pairing failed, female ticks="+female.tickCount+", male ticks="+male.tickCount);
            world.getBlockState(pos).useWithoutItem(world,owner,new BlockHitResult(Vec3.atCenterOf(pos),Direction.UP,pos,false));
            t.assertTrue(owner.getInventory().countItem(entry("sturgeon").naturalEgg().get())==1 && world.isWaterAt(pos),"Water or egg lost");
            female.discard();
            male.discard();
            for(var p:BlockPos.betweenClosed(min,max)) world.setBlock(p,Blocks.AIR.defaultBlockState(),2);
            t.succeed();
        });
    }

    @GameTest(batch="wildlife",template = "dinoworld:empty")
    public void profilesAndSterility(GameTestHelper t) {
        var data=WildlifeProfiles.DATA;
        for(var ids:List.of(data.packs(),data.herds(),data.solitary(),data.guards(),data.territories().keySet(),
                data.nightHunters(),data.liveBearing())) for(String id:ids) entry(id);
        int sterile=0;
        var p=t.absolutePos(new BlockPos(1,81,1));
        for(var e:DinoRegistry.ENTRIES) if(e.species().hybrid()!=null) {
            var female=animal(t,e.species().id(),p,true);
            var keeper=t.makeMockPlayer(GameType.SURVIVAL);
            female.bond(keeper);
            var ration=new ItemStack(Expansion.item("carnivore_ration"));
            WildlifeBreeding.offer(t.getLevel(),female,keeper,ration);
            t.assertTrue(!ration.isEmpty() && !com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(female).contains(WildlifeBreeding.READY),"Fertile hybrid");
            female.discard();
            sterile++;
        }
        t.assertTrue(sterile==18,"Hybrid count");
        t.succeed();
    }
}
