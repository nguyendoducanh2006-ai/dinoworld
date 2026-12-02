package com.dinoworldteam.dinoworld.gameplay;
import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import net.minecraft.core.*;
import net.minecraft.core.registries.*;
import net.minecraft.gametest.framework.*;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.*;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.*;
import net.neoforged.neoforge.gametest.*;

@GameTestHolder(DinoWorld.ID)
@PrefixGameTestTemplate(false)
public class ExpansionGameTests {
    private static Block block(String id){return BuiltInRegistries.BLOCK.get(DinoWorld.id(id));}
    private static DinoRegistry.Entry species(String id){return DinoRegistry.ENTRIES.stream().filter(e->e.species().id().equals(id)).findFirst().orElseThrow();}
    private static void operate(GameTestHelper t,BlockPos pos,ServerPlayer p,Item item){
        p.setItemInHand(InteractionHand.MAIN_HAND,new ItemStack(item));
        t.getLevel().getBlockState(pos).useItemOn(p.getMainHandItem(),t.getLevel(),p,InteractionHand.MAIN_HAND,new BlockHitResult(Vec3.atCenterOf(pos),Direction.UP,pos,false));
    }
    @GameTest(template="empty",timeoutTicks=120)
    public static void analyzeAndIncubate(GameTestHelper t){
        var p=t.makeMockServerPlayerInLevel();var world=t.getLevel();var pos=t.absolutePos(new BlockPos(1,2,1));
        world.setBlockAndUpdate(pos,block("dna_analyzer").defaultBlockState());
        for(boolean cold:new boolean[]{false,true}){
            p.getInventory().clearContent();
            operate(t,pos,p,Expansion.item(cold?"frozen_meat":"mesozoic_fossil"));
            t.assertTrue(DinoRegistry.ENTRIES.stream().anyMatch(e->e.species().hybrid()==null && Expansion.ice(e.species())==cold && p.getInventory().contains(e.dna().get().getDefaultInstance())),"Wrong era DNA output");
        }
        var animal=species("dodo");
        p.setItemInHand(InteractionHand.OFF_HAND,new ItemStack(Items.EGG));
        operate(t,pos,p,animal.dna().get());
        t.assertTrue(p.getInventory().contains(new ItemStack(animal.embryo().get())),"Expected dodo embryo");
        world.setBlockAndUpdate(pos,block("egg_incubator").defaultBlockState());operate(t,pos,p,animal.embryo().get());
        var storage=(LabStorage)world.getBlockEntity(pos);
        t.assertTrue(storage.slot.is(animal.embryo().get()),"Incubator must hold embryo");
        storage.progress=Expansion.CONFIG.incubationTicks()-1;
        t.succeedWhen(()->{
            t.assertTrue(storage.slot.isEmpty(),"Waiting for hatch");
            t.assertTrue(!world.getEntitiesOfClass(com.dinoworldteam.dinoworld.entity.Dinosaur.class,new AABB(pos).inflate(6),d->d.isBaby()&&d.species().id().equals("dodo")).isEmpty(),"Expected juvenile");
        });
    }
    @GameTest(template="empty")
    public static void feederWaterAndSedation(GameTestHelper t){
        var world=t.getLevel();var pos=t.absolutePos(new BlockPos(1,2,1));
        world.setBlockAndUpdate(pos,block("feeder").defaultBlockState());
        var storage=(LabStorage)world.getBlockEntity(pos);storage.slot=new ItemStack(Expansion.item("herbivore_ration"),2);
        var grazer=species("triceratops").type().get().create(world);
        grazer.setPos(pos.getX()+1.5,pos.getY(),pos.getZ()+.5);Care.change(grazer,"Hunger",-70);grazer.tickCount=40;Care.tick(grazer);
        t.assertTrue(Care.stat(grazer,"Hunger")==75 && storage.slot.getCount()==1,"Feeder consumption");
        world.setBlockAndUpdate(pos.east(),net.minecraft.world.level.block.Blocks.WATER.defaultBlockState());
        Care.change(grazer,"Thirst",-70);Care.tick(grazer);t.assertTrue(Care.stat(grazer,"Thirst")==65,"Drinking from water");
        var hybrid=species("indoraptor").type().get().create(world);
        for(int i=0;i<8;i++)Care.dart(hybrid,false);
        t.assertTrue(!Care.asleep(hybrid),"Basic darts must not sedate hybrids");
        for(int i=0;i<4;i++)Care.dart(hybrid,true);
        t.assertTrue(Care.asleep(hybrid)&&hybrid.isNoAi(),"Apex sedation");
        var predator=species("t_rex").type().get().create(world);
        for(int i=0;i<4;i++)Care.dart(predator,false);
        t.assertTrue(Care.asleep(predator)&&Care.tier(predator)==2,"Large predator sedation");t.succeed();
    }
    @GameTest(template="empty",timeoutTicks=1800)
    public static void portalsBossesAndReturn(GameTestHelper t){
        var p=t.makeMockServerPlayerInLevel();var origin=t.getLevel();var pos=t.absolutePos(new BlockPos(1,3,1));
        var machine=block("time_machine").defaultBlockState();origin.setBlockAndUpdate(pos,machine);
        var sequence=t.startSequence();
        for(boolean ice:new boolean[]{false,true}){
            sequence.thenExecute(()->{
            origin.removeBlock(pos.above(),false);origin.removeBlock(pos.above(2),false);
            operate(t,pos,p,Expansion.item(ice?"ice_age_portal_key":"mesozoic_portal_key"));
            var gate=origin.getBlockState(pos.above());
            var gateTop=origin.getBlockState(pos.above(2));
            t.assertTrue(gate.is(block(ice?"ice_age_gate":"mesozoic_gate"))
                    && gateTop.is(block(ice?"ice_age_gate":"mesozoic_gate"))
                    && gate.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF)==DoubleBlockHalf.LOWER
                    && gateTop.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF)==DoubleBlockHalf.UPPER,
                    "Expected active 2-half gate");
            p.setPos(pos.getX()+.5,pos.getY()+1,pos.getZ()+.5);p.setPortalCooldown(0);
            gate.entityInside(origin,pos.above(),p);
            var era=p.serverLevel();t.assertTrue(era.dimension().location().equals(DinoWorld.id(ice?"ice_age_era":"dinosaur_era")),"Travel into era (ice="+ice+", got="+era.dimension().location()+")");
            });
            sequence.thenWaitUntil(()->{var era=p.serverLevel();var bosses=era.getEntitiesOfClass(EraBoss.class,p.getBoundingBox().inflate(50));
            var bc=new net.minecraft.world.level.ChunkPos(p.blockPosition().east(12));
            t.assertTrue(bosses.size()==1&&bosses.getFirst().getMaxHealth()==400&&bosses.getFirst().frost==ice && bosses.getFirst().getY()>era.getMinBuildHeight()+8,
                    "Expected era guardian in "+era.dimension().location()+" (near="+bosses.size()+", entLoaded="+era.areEntitiesLoaded(bc.toLong())+", entTick="+era.isPositionEntityTicking(p.blockPosition().east(12))+")");
            });
            sequence.thenExecute(()->{var era=p.serverLevel();var returnPos=p.blockPosition().east(2);p.setPortalCooldown(0);
            var retLo=era.getBlockState(returnPos);
            var retUp=era.getBlockState(returnPos.above());
            t.assertTrue(retLo.is(block(ice?"ice_age_gate":"mesozoic_gate"))
                    && retLo.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF)==DoubleBlockHalf.LOWER
                    && retLo.getValue(BlockStateProperties.HORIZONTAL_FACING)==Direction.WEST
                    && retUp.is(block(ice?"ice_age_gate":"mesozoic_gate"))
                    && retUp.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF)==DoubleBlockHalf.UPPER
                    && retUp.getValue(BlockStateProperties.HORIZONTAL_FACING)==Direction.WEST,
                    "Expected Boss Arena return Chrono-Gate aligned WEST with lower/upper halves");
            t.assertTrue(era.getBlockState(returnPos.above(4)).is(ice?net.minecraft.world.level.block.Blocks.BLUE_ICE:net.minecraft.world.level.block.Blocks.GILDED_BLACKSTONE)
                    && era.getBlockState(returnPos.below()).is(ice?net.minecraft.world.level.block.Blocks.POLISHED_DEEPSLATE:net.minecraft.world.level.block.Blocks.POLISHED_BLACKSTONE_BRICKS),
                    "Expected upgraded boss arena return portal arch & causeway floor");
            retLo.entityInside(era,returnPos,p);
            t.assertTrue(p.level()==origin,"Return gate");
            });
        }
        sequence.thenSucceed();
    }
}
