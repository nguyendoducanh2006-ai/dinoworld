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
            LabStorage.disableRandomFailuresForTest=true;LabStorage.forceFossilDnaForTest=true;
            try{operate(t,pos,p,Expansion.item(cold?"frozen_meat":"mesozoic_fossil"));}finally{LabStorage.disableRandomFailuresForTest=false;LabStorage.forceFossilDnaForTest=false;}
            t.assertTrue(DinoRegistry.ENTRIES.stream().anyMatch(e->e.species().hybrid()==null && Expansion.ice(e.species())==cold && p.getInventory().contains(e.dna().get().getDefaultInstance())),"Wrong era DNA output");
        }
        var animal=species("dodo");
        p.setItemInHand(InteractionHand.OFF_HAND,new ItemStack(Items.EGG));
        LabStorage.disableRandomFailuresForTest=true;
        try{operate(t,pos,p,animal.dna().get());}finally{LabStorage.disableRandomFailuresForTest=false;}
        t.assertTrue(p.getInventory().contains(new ItemStack(animal.embryo().get())),"Expected dodo embryo");
        world.setBlockAndUpdate(pos,block("egg_incubator").defaultBlockState());operate(t,pos,p,animal.embryo().get());
        var storage=(LabStorage)world.getBlockEntity(pos);
        storage.skipFailureForTest=true;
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
    // GameTestServer runs unpaced ticks while chunk workers generate the destinations.
    @GameTest(template="empty",timeoutTicks=60000)
    public static void portalsBossesAndReturn(GameTestHelper t){
        var p=t.makeMockServerPlayerInLevel();var origin=t.getLevel();var pos=t.absolutePos(new BlockPos(5,3,2));
        var machine=block("time_machine").defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH);
        origin.setBlockAndUpdate(pos,machine);
        Direction right=Direction.NORTH.getCounterClockWise();
        var sequence=t.startSequence();
        for(boolean ice:new boolean[]{false,true}){
            final BlockPos[] bossGround=new BlockPos[1];
            sequence.thenExecute(()->{
                for(int col=1;col<=4;col++)for(int dy=0;dy<=4;dy++)origin.removeBlock(pos.relative(right,col).above(dy),false);
                operate(t,pos,p,Expansion.item(ice?"ice_age_portal_key":"mesozoic_portal_key"));
                BlockPos gatePos=pos.relative(right,2).above();
                var gate=origin.getBlockState(gatePos);
                var gateTop=origin.getBlockState(gatePos.above(2));
                var frame=origin.getBlockState(pos.relative(right,1).above(4));
                t.assertTrue(gate.is(block(ice?"ice_age_gate":"mesozoic_gate"))
                        && gateTop.is(block(ice?"ice_age_gate":"mesozoic_gate"))
                        && gate.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF)==DoubleBlockHalf.LOWER
                        && gateTop.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF)==DoubleBlockHalf.UPPER
                        && !frame.isAir(),
                        "Expected active 4x5 portal to the right of time_machine");
                p.setPos(gatePos.getX()+.5,gatePos.getY(),gatePos.getZ()+.5);p.setPortalCooldown(0);
            });
            sequence.thenWaitUntil(()->{
                BlockPos gatePos=pos.relative(right,2).above();
                origin.getBlockState(gatePos).entityInside(origin,gatePos,p);
                var era=p.serverLevel();
                t.assertTrue(era.dimension().location().equals(DinoWorld.id(ice?"ice_age_era":"dinosaur_era")),
                        "Travel into era (ice="+ice+", got="+era.dimension().location()+")");
            });
            sequence.thenExecute(()->{
                var era=p.serverLevel();
                // Safe arrival: no boss directly at spawn
                var nearBosses=era.getEntitiesOfClass(EraBoss.class,p.getBoundingBox().inflate(100));
                t.assertTrue(nearBosses.isEmpty(),"Arriving through portal must land safely without an immediate boss");
                // Boss Locator Map points to nearest distributed boss (>=1000 blocks away from origin & other sectors)
                p.setItemInHand(InteractionHand.MAIN_HAND,new ItemStack(Expansion.item("boss_locator_map")));
                var mapRes=Expansion.item("boss_locator_map").use(era,p,InteractionHand.MAIN_HAND);
                t.assertTrue(mapRes.getResult().consumesAction(),"boss_locator_map must create locator map inside era");
                BlockPos c1=TimeTravel.bossCenterForSector(1,0);
                BlockPos c2=TimeTravel.bossCenterForSector(0,1);
                t.assertTrue(Math.hypot(c1.getX()-c2.getX(),c1.getZ()-c2.getZ())>=1000.0,"Distributed boss arenas must be >=1000 blocks apart");
            });
            sequence.thenWaitUntil(()->{
                bossGround[0]=TimeTravel.ensureBossSectorAt(p.serverLevel(),1,0,ice);
                t.assertTrue(bossGround[0]!=null,"Wait for arena chunks");
            });
            sequence.thenWaitUntil(()->{
                var era=p.serverLevel();
                var bosses=era.getEntitiesOfClass(EraBoss.class,new AABB(bossGround[0]).inflate(50));
                t.assertTrue(bosses.size()==1&&bosses.getFirst().getMaxHealth()==400&&bosses.getFirst().frost==ice,
                        "Expected distributed EraBoss in sector (1,0)");
            });
            sequence.thenExecute(()->{
                var era=p.serverLevel();
                // Verify 4x5 return portal behind player
                var returnPos=p.blockPosition().east(2).above();
                p.setPortalCooldown(0);
                var retGate=era.getBlockState(returnPos);
                t.assertTrue(retGate.is(block(ice?"ice_age_gate":"mesozoic_gate"))
                        && retGate.getValue(BlockStateProperties.HORIZONTAL_FACING)==Direction.WEST,
                        "Expected 4x5 return portal next to landing pad");
                retGate.entityInside(era,returnPos,p);
                t.assertTrue(p.level()==origin,"Return gate must teleport player back cleanly");
            });
            sequence.thenIdle(2);
        }
        sequence.thenSucceed();
    }
    @GameTest(template="empty")
    public static void tranqMagazineFireAndReload(GameTestHelper t){
        var p=t.makeMockPlayer(net.minecraft.world.level.GameType.SURVIVAL);var world=t.getLevel();
        var anchor=t.absolutePos(new BlockPos(2,2,2));
        p.setPos(anchor.getX()+.5,anchor.getY(),anchor.getZ()+.5);
        p.getInventory().clearContent();
        ItemStack gun=new ItemStack(Expansion.item("basic_tranq_rifle"));
        p.setItemInHand(InteractionHand.MAIN_HAND,gun);
        t.assertTrue(TranqItem.getAmmo(gun)==6,"Basic rifle must initialize with 6 darts");
        t.assertTrue(TranqItem.tryFire(p,InteractionHand.MAIN_HAND,true),"Left-click fire with loaded ammo must succeed");
        t.assertTrue(TranqItem.getAmmo(gun)==5,"Firing must consume 1 dart from magazine");
        t.assertTrue(!world.getEntitiesOfClass(net.minecraft.world.entity.projectile.Snowball.class,p.getBoundingBox().inflate(12),e->e.getTags().contains("dw_dart")).isEmpty(),"Firing must spawn dw_dart projectile");
        // Empty magazine and test R-key reload consuming darts from inventory
        TranqItem.setAmmo(gun,0);
        p.getCooldowns().removeCooldown(gun.getItem());
        p.getInventory().setItem(5,new ItemStack(Expansion.item("tranq_dart"),10));
        t.assertTrue(TranqItem.startReload(p,InteractionHand.MAIN_HAND) && TranqItem.isReloading(gun),"startReload must begin reload timer");
        int ticks=((TranqItem)gun.getItem()).reloadTicks();
        for(int i=0;i<ticks;i++)gun.inventoryTick(world,p,0,true);
        t.assertTrue(!TranqItem.isReloading(gun) && TranqItem.getAmmo(gun)==6,"Completed reload must refill magazine to 6");
        t.assertTrue(TranqItem.countSpareDarts(p,gun)==4,"Completed reload must consume 6 spare darts from inventory");
        t.succeed();
    }
}
