package com.dinoworldteam.dinoworld.test;

import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.gameplay.LabStorage;
import net.minecraft.util.RandomSource;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import net.minecraft.core.registries.Registries;
import java.util.stream.Collectors;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.*;
import net.neoforged.neoforge.gametest.*;

@GameTestHolder("dinoworld")
@PrefixGameTestTemplate(false)
public class SpeciesGameTests {
    private static final java.util.Set<String> REFUGE_SPECIES=java.util.Set.of("t_rex","triceratops","velociraptor","stegosaurus","brachiosaurus","parasauralophus","spinosaurus","ankylosaurus","pteranodon","therizinosaurus");
    private static final java.util.Set<String> REFUGE_BIOMES=java.util.Set.of("minecraft:mushroom_fields","minecraft:bamboo_jungle","minecraft:sparse_jungle","minecraft:old_growth_pine_taiga","minecraft:old_growth_spruce_taiga");
    @GameTest(batch="species",template="empty")
    public static void createSpeciesAndSpliceParents(GameTestHelper test){
        var byId=DinoRegistry.ENTRIES.stream().collect(Collectors.toMap(e->e.species().id(),e->e));
        test.assertTrue(byId.size()==127,"Expected 127 species");
        var player=test.makeMockPlayer(GameType.SURVIVAL);
        var pos=test.absolutePos(new BlockPos(0,1,0));
        var state=net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("hybrid_splicing_chamber")).defaultBlockState();
        test.getLevel().setBlockAndUpdate(pos,state);
        var era=com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(SpeciesGameTests.class.getResourceAsStream("/dinoworld/era_spawns.json"))).getAsJsonObject();
        state.getBlock().setPlacedBy(test.getLevel(),pos,state,player,state.getBlock().asItem().getDefaultInstance());
        var upper=test.getLevel().getBlockState(pos.above());
        test.assertTrue(upper.is(state.getBlock()),"Chamber upper half");
        com.dinoworldteam.dinoworld.gameplay.LabStorage.disableRandomFailuresForTest = true;
        try {
        int hybrids=0;
        for(var entry:byId.values()){
            var species=entry.species();
            var animal=entry.type().get().create(test.getLevel());
            test.assertTrue(animal!=null && animal.getMaxHealth()==species.maxHealth(),"Attributes for "+species.id());
            test.assertTrue(animal.skin().equals(animal.female()?"female":"male"),"Adult gendered skin for "+species.id());
            animal.restPose("sleep");
            test.assertTrue(animal.skin().equals(animal.female()?"female_sleeping":"male_sleeping"),"Sleeping skin for "+species.id());
            animal.restPose("");
            animal.setRareMorph(true);
            test.assertTrue(animal.skin().equals(species.altMorphName()),"Rare morph skin for "+species.id());
            animal.setRareMorph(false);
            animal.hatch();test.assertTrue(animal.skin().equals("juvenile"),"Juvenile "+species.id());
            CompoundTag nbt=new CompoundTag();
            animal.saveWithoutId(nbt);nbt.putBoolean("Skeleton",true);animal.load(nbt);
            test.assertTrue(animal.skin().equals("skeleton") && animal.isNoAi(),"Museum "+species.id());
            var biomes=test.getLevel().registryAccess().registryOrThrow(Registries.BIOME);
            var actual=new java.util.HashSet<String>();
            biomes.entrySet().forEach(b->{
                if(b.getValue().getMobSettings().getMobs(entry.type().get().getCategory()).unwrap().stream()
                        .anyMatch(spawn->spawn.type==entry.type().get()))actual.add(b.getKey().location().toString());
            });
            var expected=new java.util.HashSet<>(species.spawnBiomes());era.getAsJsonArray(species.id()).forEach(b->expected.add("dinoworld:"+b.getAsString()));
            if(REFUGE_SPECIES.contains(species.id()))expected.addAll(REFUGE_BIOMES);
            test.assertTrue(actual.equals(expected),"Spawn biomes for "+species.id()+": "+actual);
            if(species.hybrid()==null)continue;
            hybrids++;
            player.getInventory().clearContent();
            var parents=species.hybrid().parents();
            var mutagenItem=com.dinoworldteam.dinoworld.gameplay.Expansion.item("mutagen_dna");
            player.getInventory().setItem(5,new ItemStack(mutagenItem,64));
            player.getInventory().setItem(6,new ItemStack(mutagenItem,64));
            player.setItemInHand(InteractionHand.MAIN_HAND,new ItemStack(byId.get(parents.getLast()).dna().get()));
            player.setItemInHand(InteractionHand.OFF_HAND,new ItemStack(byId.get(parents.getFirst()).dna().get()));
            (hybrids%2==0?state:upper).useItemOn(player.getMainHandItem(),test.getLevel(),player,InteractionHand.MAIN_HAND,new BlockHitResult(Vec3.atCenterOf(pos),Direction.UP,pos,false));
            test.assertTrue(player.getInventory().contains(new ItemStack(entry.embryo().get())),"Recipe for "+species.id());
        }
        test.assertTrue(hybrids==18,"Expected 18 hybrid recipes");
        long overworldNatural = byId.values().stream().filter(e -> !e.species().spawnBiomes().isEmpty()).count();
        test.assertTrue(overworldNatural == 109, "Expected all 109 natural species in Overworld, got " + overworldNatural);
        test.assertTrue(!byId.get("t_rex").species().spawnBiomes().isEmpty()
                        && !byId.get("triceratops").species().spawnBiomes().isEmpty()
                        && !byId.get("woolly_mammoth").species().spawnBiomes().isEmpty()
                        && !byId.get("javan_rhinoceros").species().spawnBiomes().isEmpty(),
                "Natural prehistoric and living species must spawn in Overworld");
        var eraBiomeReg = test.getLevel().registryAccess().registryOrThrow(Registries.BIOME);
        for (String eraId : java.util.List.of("fern_forest", "cycad_lowlands", "glacial_taiga", "mammoth_steppe")) {
            var eb = eraBiomeReg.get(com.dinoworldteam.dinoworld.DinoWorld.id(eraId));
            test.assertTrue(eb != null && eb.getMobSettings().getCreatureProbability() >= 0.45f,
                    "Expected boosted creature spawn probability in dinoworld:" + eraId);
            boolean hasBoosted = eb.getMobSettings().getMobs(net.minecraft.world.entity.MobCategory.CREATURE).unwrap()
                    .stream().anyMatch(sd -> sd.getWeight().asInt() >= 24);
            test.assertTrue(hasBoosted, "Expected boosted spawn weight >= 24 in dinoworld:" + eraId);
            for (String modernId : java.util.List.of("javan_rhinoceros", "alligator_gar", "arapaima", "coelacanth")) {
                var mType = byId.get(modernId).type().get();
                boolean hasModern = eb.getMobSettings().getMobs(mType.getCategory()).unwrap().stream().anyMatch(sd -> sd.type == mType);
                test.assertTrue(!hasModern, "Modern extant species " + modernId + " must not spawn inside dinoworld:" + eraId);
            }
        }
        for (String iceId : java.util.List.of("glacial_taiga", "mammoth_steppe", "ice_valley")) {
            var ib = eraBiomeReg.get(com.dinoworldteam.dinoworld.DinoWorld.id(iceId));
            boolean hasRabbit = ib.getMobSettings().getMobs(net.minecraft.world.entity.MobCategory.CREATURE).unwrap()
                    .stream().anyMatch(sd -> sd.type == net.minecraft.world.entity.EntityType.RABBIT);
            boolean hasFox = ib.getMobSettings().getMobs(net.minecraft.world.entity.MobCategory.CREATURE).unwrap()
                    .stream().anyMatch(sd -> sd.type == net.minecraft.world.entity.EntityType.FOX);
            test.assertTrue(hasRabbit && hasFox, "Ice Age biome " + iceId + " must keep vanilla Rabbit and Fox");
        }
        var tab=DinoRegistry.TAB.get();
        test.assertTrue(tab.hasSearchBar(),"DinoWorld creative tab must have search bar");
        test.assertTrue(!tab.getIconItem().isEmpty(),"DinoWorld creative tab icon");
        tab.buildContents(new net.minecraft.world.item.CreativeModeTab.ItemDisplayParameters(test.getLevel().enabledFeatures(),true,test.getLevel().registryAccess()));
        var expectedItems=net.minecraft.core.registries.BuiltInRegistries.ITEM.entrySet().stream()
                .filter(e->e.getKey().location().getNamespace().equals(com.dinoworldteam.dinoworld.DinoWorld.ID))
                .map(java.util.Map.Entry::getValue).collect(Collectors.toSet());
        var displayedItems=tab.getDisplayItems().stream().map(ItemStack::getItem).collect(Collectors.toSet());
        test.assertTrue(displayedItems.equals(expectedItems) && tab.getDisplayItems().size()==expectedItems.size(),
                "Creative tab mismatch: displayed="+tab.getDisplayItems().size()+", unique="+displayedItems.size()+", expected="+expectedItems.size());
        for(var mId:java.util.List.of("dna_analyzer","archaeology_analyzer","egg_incubator","dna_splicer","hybrid_splicing_chamber","food_synthesizer","feeder","time_machine")){
            var blk=net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id(mId));
            test.assertTrue(blk.defaultBlockState().hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.HORIZONTAL_FACING),"Missing FACING on "+mId);
        }
        var chamberPos=pos.east(2);
        var eastChamber=state.setValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.HORIZONTAL_FACING,Direction.EAST);
        test.getLevel().setBlockAndUpdate(chamberPos,eastChamber);
        state.getBlock().setPlacedBy(test.getLevel(),chamberPos,eastChamber,player,state.getBlock().asItem().getDefaultInstance());
        var eastUpper=test.getLevel().getBlockState(chamberPos.above());
        test.assertTrue(eastUpper.is(state.getBlock()) && eastUpper.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.HORIZONTAL_FACING)==Direction.EAST,"HybridChamber upper half must preserve FACING");
        var guideIds=new java.util.HashSet<String>();
        for(var ge:com.dinoworldteam.dinoworld.gameplay.GuidebookData.entries()){
            for(var gid:ge.items()){
                var loc=gid.contains(":")?net.minecraft.resources.ResourceLocation.parse(gid):com.dinoworldteam.dinoworld.DinoWorld.id(gid);
                test.assertTrue(net.minecraft.core.registries.BuiltInRegistries.ITEM.containsKey(loc),"Unknown guidebook item "+gid);
                if(loc.getNamespace().equals(com.dinoworldteam.dinoworld.DinoWorld.ID))guideIds.add(loc.getPath());
            }
        }
        var expectedNames=expectedItems.stream().map(i->net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(i).getPath()).collect(Collectors.toSet());
        test.assertTrue(guideIds.equals(expectedNames),"Guidebook missing items: "+expectedNames.stream().filter(x->!guideIds.contains(x)).toList());
        test.assertTrue(test.getLevel().getRecipeManager().byKey(com.dinoworldteam.dinoworld.DinoWorld.id("guidebook")).isPresent(),"Missing guidebook crafting recipe");
        verifyRecipesAndGuis(test,byId);
        } finally {
            com.dinoworldteam.dinoworld.gameplay.LabStorage.disableRandomFailuresForTest = false;
        }
        test.succeed();
    }

    private static void verifyRecipesAndGuis(GameTestHelper test, java.util.Map<String, DinoRegistry.Entry> byId) {
        var world=test.getLevel();
        var player=GameTestPlayers.creative(test);
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.Expansion.LAB_MENU.get()!=null,"Missing LAB_MENU registration");

        // Verify all non-plank, non-guidebook crafting recipes are 3x3 ShapedRecipe with 6..9 non-empty ingredients
        int harderRecipes=0;
        for(var holder:world.getRecipeManager().getAllRecipesFor(net.minecraft.world.item.crafting.RecipeType.CRAFTING)){
            if(!holder.id().getNamespace().equals(com.dinoworldteam.dinoworld.DinoWorld.ID))continue;
            String path=holder.id().getPath();
            if(path.endsWith("_planks")||path.equals("guidebook"))continue;
            harderRecipes++;
            test.assertTrue(holder.value() instanceof net.minecraft.world.item.crafting.ShapedRecipe,
                    "Expected ShapedRecipe for "+path);
            int itemCount=(int)holder.value().getIngredients().stream().filter(i->!i.isEmpty()).count();
            test.assertTrue(itemCount>=6 && itemCount<=9,
                    "Expected 6..9 ingredients in "+path+", got "+itemCount);
        }
        test.assertTrue(harderRecipes==72,"Expected 72 harder crafting recipes, got "+harderRecipes);
        test.assertTrue(!net.minecraft.core.registries.BuiltInRegistries.ITEM.containsKey(com.dinoworldteam.dinoworld.DinoWorld.id("dinosaur_bone"))
                && !net.minecraft.core.registries.BuiltInRegistries.ITEM.containsKey(com.dinoworldteam.dinoworld.DinoWorld.id("ice_age_bone")),
                "dinosaur_bone and ice_age_bone must be removed");
        test.assertTrue(net.minecraft.core.registries.BuiltInRegistries.ITEM.containsKey(com.dinoworldteam.dinoworld.DinoWorld.id("mutagen_dna"))
                && net.minecraft.core.registries.BuiltInRegistries.ITEM.containsKey(com.dinoworldteam.dinoworld.DinoWorld.id("boss_locator_map")),
                "mutagen_dna and boss_locator_map must be registered");

        // 1) DNA Analyzer GUI BlockEntity ticking (fossil -> DNA, natural DNA + Egg -> Embryo)
        var workPos=test.absolutePos(new BlockPos(2,2,0));
        world.setBlockAndUpdate(workPos,net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("dna_analyzer")).defaultBlockState());
        var dnaLab=(com.dinoworldteam.dinoworld.gameplay.LabStorage)world.getBlockEntity(workPos);
        test.assertTrue(dnaLab!=null,"Expected LabStorage on dna_analyzer");
        dnaLab.setItem(0,new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("mesozoic_fossil")));
        com.dinoworldteam.dinoworld.gameplay.LabStorage.forceFossilDnaForTest=true;
        for(int i=0;i<60;i++)dnaLab.tick(world);
        com.dinoworldteam.dinoworld.gameplay.LabStorage.forceFossilDnaForTest=false;
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.LabStorage.isNaturalDna(dnaLab.getItem(2)),"DNA Analyzer GUI tick should output natural DNA");
        // Keep the 400-sample yield check independent of other world activity.
        var yieldRandom = RandomSource.create(917324L);
        int dnaCount=0;
        for(int i=0;i<400;i++){
            if(com.dinoworldteam.dinoworld.gameplay.LabStorage.isNaturalDna(com.dinoworldteam.dinoworld.gameplay.LabStorage.rollFossilResult(yieldRandom,false)))dnaCount++;
        }
        test.assertTrue(dnaCount>=120&&dnaCount<=200,"Expected ~40% DNA yield from fossils, got "+dnaCount+"/400");
        dnaLab.clearContent();
        dnaLab.setItem(0,new ItemStack(byId.get("dodo").dna().get()));
        dnaLab.setItem(1,new ItemStack(net.minecraft.world.item.Items.EGG));
        for(int i=0;i<60;i++)dnaLab.tick(world);
        test.assertTrue(dnaLab.getItem(2).is(byId.get("dodo").embryo().get()),"DNA Analyzer GUI tick should combine DNA+Egg into Embryo");

        // 2) Archaeology Analyzer GUI BlockEntity ticking (plant fossil -> plant)
        world.setBlockAndUpdate(workPos,net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("archaeology_analyzer")).defaultBlockState());
        var archLab=(com.dinoworldteam.dinoworld.gameplay.LabStorage)world.getBlockEntity(workPos);
        test.assertTrue(archLab!=null,"Expected LabStorage on archaeology_analyzer");
        archLab.setItem(0,new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("prehistoric_plant_fossil")));
        for(int i=0;i<50;i++)archLab.tick(world);
        test.assertTrue(!archLab.getItem(1).isEmpty(),"Archaeology Analyzer GUI tick should restore a prehistoric plant");

        // 3) Hybrid Splicing Chamber GUI BlockEntity ticking (LOWER only + T. rex + Raptor + Purple Mutagen DNA -> Indominus)
        var chamberBlock=net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("hybrid_splicing_chamber"));
        var lowerState=chamberBlock.defaultBlockState();
        world.setBlockAndUpdate(workPos,lowerState);
        chamberBlock.setPlacedBy(world,workPos,lowerState,player,ItemStack.EMPTY);
        test.assertTrue(world.getBlockEntity(workPos.above())==null,"Hybrid Chamber upper half should not allocate a second LabStorage");
        var hybLab=(com.dinoworldteam.dinoworld.gameplay.LabStorage)world.getBlockEntity(workPos);
        test.assertTrue(hybLab!=null,"Expected LabStorage on hybrid_splicing_chamber lower half");
        hybLab.setItem(0,new ItemStack(byId.get("t_rex").dna().get()));
        hybLab.setItem(1,new ItemStack(byId.get("velociraptor").dna().get()));
        var mutItem=com.dinoworldteam.dinoworld.gameplay.Expansion.item("mutagen_dna");
        hybLab.setItem(2,new ItemStack(mutItem,64));
        hybLab.tick(world);
        hybLab.setItem(2,new ItemStack(mutItem,64));
        for(int i=0;i<100;i++)hybLab.tick(world);
        test.assertTrue(hybLab.getItem(3).is(byId.get("indominus_rex").embryo().get()),"Hybrid Chamber GUI tick should produce Indominus rex embryo");
        world.removeBlock(workPos.above(),false);

        // 4) Food Synthesizer GUI BlockEntity ticking (2x beef -> carnivore_ration)
        world.setBlockAndUpdate(workPos,net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("food_synthesizer")).defaultBlockState());
        var foodLab=(com.dinoworldteam.dinoworld.gameplay.LabStorage)world.getBlockEntity(workPos);
        test.assertTrue(foodLab!=null,"Expected LabStorage on food_synthesizer");
        foodLab.setItem(0,new ItemStack(net.minecraft.world.item.Items.BEEF,2));
        for(int i=0;i<40;i++)foodLab.tick(world);
        test.assertTrue(foodLab.getItem(2).is(com.dinoworldteam.dinoworld.gameplay.Expansion.item("carnivore_ration")),"Food Synthesizer GUI tick should output carnivore_ration");

        // 5) Automatic Feeder 6-slot helper check (Slot 2 non-zero works alongside Slot 0)
        world.setBlockAndUpdate(workPos,net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("feeder")).defaultBlockState());
        var feederLab=(com.dinoworldteam.dinoworld.gameplay.LabStorage)world.getBlockEntity(workPos);
        feederLab.setItem(2,new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("herbivore_ration")));
        var trike=byId.get("triceratops").species();
        test.assertTrue(feederLab.hasFoodFor(trike) && feederLab.consumeFoodFor(trike)==45 && feederLab.getItem(2).isEmpty(),"Feeder multi-slot GUI helper must feed from slot 2");

        // 6) Time Machine LabMenu + Ignite button (buttonId = 0) places 4x5 portal to right of machine
        Direction tmRight=Direction.NORTH.getCounterClockWise();
        for(int col=1;col<=4;col++)for(int dy=0;dy<=4;dy++)world.removeBlock(workPos.relative(tmRight,col).above(dy),false);
        world.setBlockAndUpdate(workPos,net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("time_machine")).defaultBlockState());
        var timeLab=(com.dinoworldteam.dinoworld.gameplay.LabStorage)world.getBlockEntity(workPos);
        test.assertTrue(timeLab!=null,"Expected LabStorage on time_machine");
        timeLab.setItem(0,new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("mesozoic_portal_key")));
        player.setPos(workPos.getX()+.5, workPos.getY(), workPos.getZ()+1.5);
        var timeMenu=(com.dinoworldteam.dinoworld.gameplay.LabMenu)timeLab.createMenu(1,player.getInventory(),player);
        test.assertTrue(timeMenu.clickMenuButton(player,0),"Time Machine Ignite button should open 4x5 portal to right of machine");
        var gateLo=world.getBlockState(workPos.relative(tmRight,2).above(1));
        var gateHi=world.getBlockState(workPos.relative(tmRight,2).above(3));
        var gateBlock=net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("mesozoic_gate"));
        test.assertTrue(gateLo.is(gateBlock) && gateHi.is(gateBlock)
                && gateLo.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.DOUBLE_BLOCK_HALF)==net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER
                && gateHi.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.DOUBLE_BLOCK_HALF)==net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER
                && gateLo.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.HORIZONTAL_FACING)==net.minecraft.core.Direction.NORTH
                && !world.isEmptyBlock(workPos.relative(tmRight,1).above(4)),
                "Expected 4x5 frame & 2x3 directional mesozoic_gate to right of time_machine");
        world.removeBlock(workPos,false);
        test.assertTrue(world.isEmptyBlock(workPos.relative(tmRight,2).above(1)) && world.isEmptyBlock(workPos.relative(tmRight,3).above(3)),
                "Removing time_machine must cleanly collapse all 2x3 gate blocks");
        verifyScannerAndGear(test, byId);
    }

    private static void verifyScannerAndGear(GameTestHelper test, java.util.Map<String, DinoRegistry.Entry> byId) {
        var world = test.getLevel();
        var player = GameTestPlayers.creative(test);
        var scannerItem = com.dinoworldteam.dinoworld.gameplay.Expansion.item("field_scanner_book");
        test.assertTrue(scannerItem instanceof com.dinoworldteam.dinoworld.gameplay.FieldScannerItem,
                "field_scanner_book must use FieldScannerItem");

        var rex = byId.get("t_rex").type().get().create(world);
        test.assertTrue(rex != null, "Expected test t_rex");
        var anchor = test.absolutePos(new BlockPos(2, 2, 2));
        player.setPos(anchor.getX() + 0.5, anchor.getY(), anchor.getZ() + 0.5);
        // Keep the target in the same loaded chunk even when the template straddles a border.
        // Never discard actors belonging to neighbouring GameTests.
        rex.setPos(player.getX()+0.25, player.getY(), player.getZ());
        test.assertTrue(world.addFreshEntity(rex) && world.getEntity(rex.getUUID())==rex,
                "Radar fixture must be in the server entity index");

        // 1) Normal air right-click -> 48m Bio-Radar applies Glowing
        player.setShiftKeyDown(false);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(scannerItem));
        scannerItem.use(world, player, InteractionHand.MAIN_HAND);
        test.assertTrue(rex.hasEffect(net.minecraft.world.effect.MobEffects.GLOWING),
                "FieldScannerItem radar pulse must highlight nearby dinosaur with Glowing");

        // 2) Shift + right-click air -> 4-page Expedition Log (including 127/127 Collection Tracker)
        player.setShiftKeyDown(true);
        scannerItem.use(world, player, InteractionHand.MAIN_HAND);
        player.setShiftKeyDown(false);
        var logBook = player.getMainHandItem().get(net.minecraft.core.component.DataComponents.WRITTEN_BOOK_CONTENT);
        test.assertTrue(logBook != null && logBook.pages().size() == 4,
                "Expected 4-page Expedition Log on Shift-use");

        // 3) Creature dossier scan -> 4 pages including Taming & Care Guide
        com.dinoworldteam.dinoworld.gameplay.Care.scan(rex, player, InteractionHand.MAIN_HAND);
        var dinoBook = player.getMainHandItem().get(net.minecraft.core.component.DataComponents.WRITTEN_BOOK_CONTENT);
        test.assertTrue(dinoBook != null && dinoBook.pages().size() == 4,
                "Expected 4-page Dossier with Taming Guide");

        // 4) Era Boss scan -> 2-page Tactical Dossier
        var boss = com.dinoworldteam.dinoworld.gameplay.TimeTravel.TYRANT.get().create(world);
        test.assertTrue(boss != null, "Expected test EraBoss");
        com.dinoworldteam.dinoworld.gameplay.FieldScannerItem.scanBoss(boss, player, InteractionHand.MAIN_HAND);
        var bossBook = player.getMainHandItem().get(net.minecraft.core.component.DataComponents.WRITTEN_BOOK_CONTENT);
        test.assertTrue(bossBook != null && bossBook.pages().size() == 2,
                "Expected 2-page Boss Tactical Dossier");

        rex.discard();
        boss.discard();
        verifyGrowthAndFriendliness(test, byId, player);
    }

    private static void verifyGrowthAndFriendliness(GameTestHelper test, java.util.Map<String, DinoRegistry.Entry> byId,
                                                    net.minecraft.server.level.ServerPlayer player) {
        var world = test.getLevel();
        var growthItem = com.dinoworldteam.dinoworld.gameplay.Expansion.item("growth_serum");
        var stuntItem = com.dinoworldteam.dinoworld.gameplay.Expansion.item("stunt_elixir");
        test.assertTrue(growthItem != net.minecraft.world.item.Items.AIR && stuntItem != net.minecraft.world.item.Items.AIR,
                "Missing growth_serum or stunt_elixir");

        var dino = byId.get("triceratops").type().get().create(world);
        test.assertTrue(dino != null, "Expected triceratops for growth test");
        var anchor = test.absolutePos(new BlockPos(3, 2, 2));
        dino.setPos(anchor.getX() + 0.5, anchor.getY(), anchor.getZ() + 0.5);
        world.addFreshEntity(dino);

        // 0) Natural maturation must require at least 30 Minecraft days (720,000 ticks)
        test.assertTrue(Dinosaur.MAX_JUVENILE_DAYS >= 30 && Dinosaur.MAX_JUVENILE_TICKS >= 30 * 24_000,
                "Natural dinosaur maturation must take at least 30 Minecraft days");

        // 0) Wild adult despawns normally; hatching, bonding, or loading with TameOwner forces persistence
        test.assertTrue(dino.removeWhenFarAway(200.0) && !dino.isPersistenceRequired(),
                "Wild adult dinosaur should still despawn when far away");
        var wildBond = byId.get("triceratops").type().get().create(world);
        wildBond.bond(player);
        test.assertTrue(wildBond.isPersistenceRequired() && !wildBond.removeWhenFarAway(200.0),
                "Taming/bonding a dinosaur must prevent far-away despawn");
        var savedTag = new net.minecraft.nbt.CompoundTag();
        wildBond.addAdditionalSaveData(savedTag);
        var loadedDino = byId.get("triceratops").type().get().create(world);
        loadedDino.readAdditionalSaveData(savedTag);
        test.assertTrue(loadedDino.isPersistenceRequired() && !loadedDino.removeWhenFarAway(200.0),
                "Loading a saved tamed dinosaur must preserve persistence");
        wildBond.discard();
        loadedDino.discard();

        // 1) Hatching -> starts tiny (0% growth, 0.35x scale, 75 friendliness) and persists
        dino.hatch();
        test.assertTrue(dino.isPersistenceRequired() && !dino.removeWhenFarAway(200.0),
                "Hatched baby dinosaur must not despawn when far away");
        dino.bond(player);
        test.assertTrue(dino.growth() == 0 && Math.abs(dino.growthScale() - 0.35f) < 0.01f
                && dino.friendliness() == 75 && dino.isBaby() && dino.skin().equals("juvenile"),
                "Hatching must initialize continuous growth & friendliness");

        // 2) Growth serum -> accelerates growth (+5% = 1.5 days) and reduces friendliness (-5)
        dino.applyGrowthSerum(player);
        test.assertTrue(dino.growth() == Dinosaur.GROWTH_SERUM_STEP && dino.growthScale() > 0.35f
                && dino.friendliness() == 75 + Dinosaur.GROWTH_SERUM_FRIENDLINESS_DELTA,
                "First growth serum should boost to 5% and lower friendliness to 70");
        for (int i = 0; i < 11; i++) dino.applyGrowthSerum(player);
        test.assertTrue(dino.growth() == 60 && dino.isBaby() && dino.friendliness() == 15,
                "Twelve growth serums should reach 60% maturity and 15 friendliness");

        // 3) Feeding recovers friendliness
        com.dinoworldteam.dinoworld.gameplay.Care.feed(dino, 45, false);
        test.assertTrue(dino.friendliness() == 30 && dino.hunger() == 100,
                "Feeding should restore hunger & recover +15 friendliness");

        for (int i = 0; i < 8; i++) {
            dino.applyGrowthSerum(player);
            if (dino.friendliness() < 40) com.dinoworldteam.dinoworld.gameplay.Care.feed(dino, 45, false);
        }
        test.assertTrue(dino.growth() == 100 && !dino.isBaby(),
                "Twenty growth serums total should reach 100% maturity");

        // 4) Stunt elixir -> shrinks (-5%) & pauses natural maturation
        dino.applyStuntElixir(player);
        test.assertTrue(dino.stunted() && dino.growth() == 100 - Dinosaur.STUNT_ELIXIR_STEP,
                "Stunt elixir should reduce growth to 95% and freeze");
        int frozenGrowth = dino.growth();
        dino.aiStep();
        test.assertTrue(dino.growth() == frozenGrowth, "Stunted dinosaur must not grow on aiStep");

        // 5) Very low friendliness -> turns hostile to owner & suffers 1.5x stress damage
        dino.setFriendliness(10);
        test.assertTrue(!dino.isAlliedTo(player), "Friendliness <20 must turn hostile against owner");
        float beforeHp = dino.getHealth();
        dino.hurt(world.damageSources().generic(), 4.0f);
        test.assertTrue(Math.abs((beforeHp - dino.getHealth()) - 6.0f) < 0.1f,
                "Friendliness <25 must take 1.5x stress damage");

        dino.discard();
    }

    @GameTest(batch="species",template="empty")
    public static void verifySaddleAndRiding(GameTestHelper test) {
        var world = test.getLevel();
        var byId = DinoRegistry.ENTRIES.stream().collect(Collectors.toMap(e -> e.species().id(), e -> e));

        long rideableCount = byId.values().stream().filter(e -> e.species().canRide()).count();
        test.assertTrue(rideableCount == 85, "Expected 85 rideable large species, got " + rideableCount);
        for (String large : java.util.List.of("t_rex", "brachiosaurus", "quetzalcoatlus", "mosasaurus", "indoraptor", "triceratops")) {
            test.assertTrue(byId.get(large).species().canRide(), large + " must be rideable");
        }
        for (String small : java.util.List.of("dodo", "compsognathus", "velociraptor", "trilobite")) {
            test.assertTrue(!byId.get(small).species().canRide(), small + " must NOT be rideable");
        }

        var saddleItem = com.dinoworldteam.dinoworld.gameplay.Expansion.item("dino_saddle");
        test.assertTrue(saddleItem != net.minecraft.world.item.Items.AIR, "Missing dinoworld:dino_saddle");

        var owner = GameTestPlayers.creative(test);
        var stranger = GameTestPlayers.creative(test);
        var anchor = test.absolutePos(new BlockPos(2, 2, 2));
        owner.setPos(anchor.getX() + 0.5, anchor.getY(), anchor.getZ() + 0.5);
        stranger.setPos(anchor.getX() + 0.5, anchor.getY(), anchor.getZ() + 1.5);

        // Small species reject saddle even when tamed and grown
        var dodo = byId.get("dodo").type().get().create(world);
        test.assertTrue(dodo != null, "Expected dodo");
        dodo.setPos(anchor.getX() + 1.5, anchor.getY(), anchor.getZ() + 0.5);
        world.addFreshEntity(dodo);
        dodo.bond(owner);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(saddleItem));
        owner.interactOn(dodo, InteractionHand.MAIN_HAND);
        test.assertTrue(!dodo.saddled() && !dodo.canMountBy(owner), "Small species must not accept saddle or mount");
        dodo.discard();

        // Giant t_rex lifecycle & owner-only riding
        var rex = byId.get("t_rex").type().get().create(world);
        test.assertTrue(rex != null, "Expected t_rex");
        rex.setPos(anchor.getX() + 1.5, anchor.getY(), anchor.getZ() + 0.5);
        world.addFreshEntity(rex);
        rex.hatch();
        rex.bond(owner);

        // 1) Baby (<80% growth) rejects saddle and mounting
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(saddleItem));
        owner.interactOn(rex, InteractionHand.MAIN_HAND);
        test.assertTrue(!rex.saddled(), "Baby t_rex must reject saddle");
        owner.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        owner.interactOn(rex, InteractionHand.MAIN_HAND);
        test.assertTrue(owner.getVehicle() == null, "Baby t_rex must reject mounting");

        for (String drug : java.util.List.of("growth_serum", "stunt_elixir")) {
            stranger.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(
                com.dinoworldteam.dinoworld.gameplay.Expansion.item(drug)));
            stranger.interactOn(rex, InteractionHand.MAIN_HAND);
            test.assertTrue(!rex.stunted() && rex.growth()==0 && rex.friendliness()==75
                && stranger.getMainHandItem().getCount()==1, "Non-owner must not change growth");
        }
        while (rex.growth() < 75) rex.applyGrowthSerum(owner);
        test.assertTrue(!rex.isRideableAdult(), "Too young at 75 percent");
        rex.applyGrowthSerum(owner);
        test.assertTrue(rex.growth()==80 && rex.isRideableAdult(), "Allow riding at 80 percent");
        var atEighty = byId.get("t_rex").type().get().create(world);
        atEighty.load(rex.saveWithoutId(new net.minecraft.nbt.CompoundTag()));
        atEighty.setFriendliness(75);
        owner.setItemInHand(InteractionHand.MAIN_HAND,new ItemStack(saddleItem));
        owner.interactOn(atEighty,InteractionHand.MAIN_HAND);
        test.assertTrue(atEighty.saddled() && atEighty.canMountBy(owner), "80 percent saddle after reload");
        owner.setItemInHand(InteractionHand.MAIN_HAND,ItemStack.EMPTY);
        owner.interactOn(atEighty,InteractionHand.MAIN_HAND);
        test.assertTrue(owner.getVehicle()==atEighty,"Owner must actually mount at 80 percent");
        owner.stopRiding();
        atEighty.discard();
        // Grow to adult & restore healthy friendliness
        while (rex.growth() < 100) rex.applyGrowthSerum(owner);
        rex.setFriendliness(75);
        test.assertTrue(rex.isRideableAdult(), "Grown t_rex should be rideable adult");

        // 2) Untamed stranger cannot saddle & owner cannot mount without saddle
        stranger.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(saddleItem));
        stranger.interactOn(rex, InteractionHand.MAIN_HAND);
        test.assertTrue(!rex.saddled(), "Non-owner must not saddle owned dinosaur");
        owner.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        owner.interactOn(rex, InteractionHand.MAIN_HAND);
        test.assertTrue(owner.getVehicle() == null, "Cannot mount without a saddle equipped");

        // 3) Owner equips dinoworld:dino_saddle
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(saddleItem));
        owner.interactOn(rex, InteractionHand.MAIN_HAND);
        test.assertTrue(rex.saddled() && rex.saddleItemId().equals("dinoworld:dino_saddle"),
                "Owner must be able to equip dinoworld:dino_saddle");

        // 4) Low friendliness (<25) refuses mount; stranger also refused
        rex.setFriendliness(20);
        owner.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        owner.interactOn(rex, InteractionHand.MAIN_HAND);
        test.assertTrue(owner.getVehicle() == null, "Friendliness <25 must refuse mounting");

        rex.setFriendliness(75);
        stranger.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        stranger.interactOn(rex, InteractionHand.MAIN_HAND);
        test.assertTrue(stranger.getVehicle() == null, "Non-owner must never mount");

        // 5) Owner mounts cleanly & controls mount
        owner.setShiftKeyDown(false);
        owner.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        owner.interactOn(rex, InteractionHand.MAIN_HAND);
        test.assertTrue(owner.getVehicle() == rex && rex.getControllingPassenger() == owner,
                "Owner must mount saddled adult t_rex and become controlling passenger");

        // 6) Friendliness dropping below 20 auto-ejects rider on aiStep
        rex.setFriendliness(15);
        rex.aiStep();
        test.assertTrue(owner.getVehicle() == null && !rex.isVehicle(),
                "Friendliness <20 must auto-eject rider");

        // 7) Shift + Shears removes saddle and drops exact saddle item
        owner.setShiftKeyDown(true);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(net.minecraft.world.item.Items.SHEARS));
        owner.interactOn(rex, InteractionHand.MAIN_HAND);
        owner.setShiftKeyDown(false);
        test.assertTrue(!rex.saddled(), "Shift+Shears must remove saddle");
        var drops = world.getEntitiesOfClass(net.minecraft.world.entity.item.ItemEntity.class, rex.getBoundingBox().inflate(3.0));
        test.assertTrue(drops.stream().anyMatch(d -> d.getItem().is(saddleItem)),
                "Shift+Shears must drop dinoworld:dino_saddle");
        drops.forEach(net.minecraft.world.entity.Entity::discard);

        // 8) Vanilla Saddle also works interchangeably
        rex.setFriendliness(75);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(net.minecraft.world.item.Items.SADDLE));
        owner.interactOn(rex, InteractionHand.MAIN_HAND);
        test.assertTrue(rex.saddled() && rex.saddleItemId().equals("minecraft:saddle"),
                "Vanilla Saddle must also equip on large dinosaurs");

        rex.discard();

        // 9) Extended lungs & no drowning when riding air-breathing aquatic/semi-aquatic species
        var waterType = net.neoforged.neoforge.common.NeoForgeMod.WATER_TYPE.value();
        var mosa = byId.get("mosasaurus").type().get().create(world);
        var spino = byId.get("spinosaurus").type().get().create(world);
        var megalodon = byId.get("megalodon").type().get().create(world);
        test.assertTrue(mosa != null && spino != null && megalodon != null, "Expected aquatic/semi-aquatic test species");
        mosa.setPos(anchor.getX() + 1.5, anchor.getY(), anchor.getZ() + 0.5);
        spino.setPos(anchor.getX() + 2.5, anchor.getY(), anchor.getZ() + 0.5);
        megalodon.setPos(anchor.getX() + 3.5, anchor.getY(), anchor.getZ() + 0.5);
        world.addFreshEntity(mosa);
        world.addFreshEntity(spino);
        world.addFreshEntity(megalodon);

        test.assertTrue(mosa.getMaxAirSupply() == 4800 && mosa.getAirSupply() == 4800,
                "Air-breathing aquatic species must have 4800-tick (4 min) lungs");
        test.assertTrue(spino.getMaxAirSupply() == 2400 && spino.getAirSupply() == 2400,
                "Air-breathing semi-aquatic species must have 2400-tick (2 min) lungs");
        test.assertTrue(!megalodon.canDrownInFluidType(waterType),
                "Gill-breathing megalodon must never drown in water");
        test.assertTrue(mosa.canDrownInFluidType(waterType),
                "Unmounted air-breathing mosasaurus still uses air supply underwater");

        mosa.bond(owner);
        owner.setShiftKeyDown(false);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(saddleItem));
        owner.interactOn(mosa, InteractionHand.MAIN_HAND);
        owner.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        owner.interactOn(mosa, InteractionHand.MAIN_HAND);
        test.assertTrue(owner.getVehicle() == mosa && !mosa.canDrownInFluidType(waterType),
                "Mounted air-breathing aquatic dinosaur must never drown while ridden");

        owner.stopRiding();
        mosa.discard();
        spino.discard();
        megalodon.discard();
        test.succeed();
    }

    @GameTest(batch="species",template="empty")
    public static void verifyStructuresAndTemplates(GameTestHelper test) {
        var world = test.getLevel();
        var mgr = world.getStructureManager();
        var settings = new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings();
        var expected = java.util.Map.ofEntries(
                java.util.Map.entry("abandoned_research_station", java.util.List.of(62, 50, 54, "dinoworld:dna_analyzer", "dinoworld:egg_incubator", "minecraft:chest")),
                java.util.Map.entry("fossil_excavation_ruins", java.util.List.of(63, 29, 63, "minecraft:bone_block", "dinoworld:mesozoic_fossil_ore", "minecraft:chest")),
                java.util.Map.entry("prehistoric_volcano", java.util.List.of(80, 54, 80, "minecraft:lava", "dinoworld:volcanic_basalt", "minecraft:chest")),
                java.util.Map.entry("meteor_impact_crater", java.util.List.of(71, 44, 71, "dinoworld:meteorite_rock", "minecraft:ancient_debris", "minecraft:chest")),
                java.util.Map.entry("frozen_mammoth_cavern", java.util.List.of(68, 52, 64, "dinoworld:ancient_glacier_ice", "minecraft:bone_block", "minecraft:brown_wool", "minecraft:chest")),
                java.util.Map.entry("sunken_marine_lab", java.util.List.of(62, 56, 62, "minecraft:prismarine_bricks", "dinoworld:dna_analyzer", "minecraft:chest")),
                java.util.Map.entry("ancient_amber_ziggurat", java.util.List.of(70, 46, 70, "minecraft:honey_block", "minecraft:shroomlight", "minecraft:chest")),
                java.util.Map.entry("ruined_aviary_biodome", java.util.List.of(62, 41, 62, "dinoworld:metasequoia_log", "dinoworld:egg_incubator", "minecraft:chest")),
                java.util.Map.entry("jurassic_gate_outpost", java.util.List.of(70, 39, 46, "dinoworld:feeder", "minecraft:chiseled_stone_bricks", "minecraft:chest")),
                java.util.Map.entry("mesozoic_dna_vault", java.util.List.of(55, 39, 55, "dinoworld:dna_analyzer", "minecraft:chest")),
                java.util.Map.entry("glacial_dna_outpost", java.util.List.of(55, 52, 55, "dinoworld:archaeology_analyzer", "minecraft:chest")),
                java.util.Map.entry("prehistoric_sanctuary_island", java.util.List.of(79, 47, 79, "dinoworld:metasequoia_log", "minecraft:chest")),
                java.util.Map.entry("prehistoric_lost_valley", java.util.List.of(79, 63, 79, "dinoworld:metasequoia_log", "minecraft:campfire", "minecraft:chest")),
                java.util.Map.entry("glacial_sanctuary_island", java.util.List.of(79, 46, 79, "dinoworld:wollemia_log", "minecraft:blue_ice", "minecraft:chest")),
                java.util.Map.entry("tyrant_ancient_arena", java.util.List.of(65, 59, 65, "minecraft:polished_blackstone_bricks")),
                java.util.Map.entry("mammoth_ancient_arena", java.util.List.of(65, 59, 65, "minecraft:stone_bricks")),
                java.util.Map.entry("mesozoic_arrival_shrine", java.util.List.of(25, 25, 25, "minecraft:mossy_stone_bricks")),
                java.util.Map.entry("glacial_arrival_shrine", java.util.List.of(25, 36, 25, "minecraft:stone_bricks")),
                java.util.Map.entry("deep_dark_fossil_sanctum", java.util.List.of(55, 32, 54, "minecraft:sculk", "dinoworld:dna_analyzer", "minecraft:chest")),
                java.util.Map.entry("ancient_city_hybrid_vault", java.util.List.of(62, 41, 62, "minecraft:reinforced_deepslate", "dinoworld:hybrid_splicing_chamber", "minecraft:chest")),
                java.util.Map.entry("nether_soul_graveyard", java.util.List.of(58, 39, 58, "minecraft:soul_soil", "dinoworld:archaeology_analyzer", "minecraft:chest")),
                java.util.Map.entry("nether_basalt_forge", java.util.List.of(54, 35, 54, "minecraft:gilded_blackstone", "dinoworld:dna_analyzer", "minecraft:chest")),
                java.util.Map.entry("end_chrono_observatory", java.util.List.of(63, 39, 63, "minecraft:end_stone_bricks", "minecraft:purpur_block", "dinoworld:hybrid_splicing_chamber", "minecraft:chest"))
        );

        // Inflate and check one NBT template per tick instead of all 23 at once.
        var sequence = test.startSequence();
        for (var e : expected.entrySet()) {
            sequence.thenExecuteAfter(1, () -> {
                String site = e.getKey();
                var vals = e.getValue();
                var opt = mgr.get(com.dinoworldteam.dinoworld.DinoWorld.id(site));
                test.assertTrue(opt.isPresent(), "Missing redesigned structure template: " + site);
                var tpl = opt.get();
                var sz = tpl.getSize();
                int ex = (int) vals.get(0), ey = (int) vals.get(1), ez = (int) vals.get(2);
                test.assertTrue(sz.getX() == ex && sz.getY() == ey && sz.getZ() == ez,
                        site + " expected size " + ex + "x" + ey + "x" + ez + ", got " + sz);
                for (int i = 3; i < vals.size(); i++) {
                    String blockId = (String) vals.get(i);
                    var blk = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(net.minecraft.resources.ResourceLocation.parse(blockId));
                    test.assertTrue(blk != net.minecraft.world.level.block.Blocks.AIR, "Unknown block " + blockId);
                    test.assertTrue(!tpl.filterBlocks(BlockPos.ZERO, settings, blk).isEmpty(),
                            site + " template missing signature block " + blockId);
                }
                var chestInfos = tpl.filterBlocks(BlockPos.ZERO, settings, net.minecraft.world.level.block.Blocks.CHEST);
                if (site.endsWith("_arena") || site.endsWith("_shrine")) {
                    test.assertTrue(chestInfos.isEmpty(), "Runtime sanctuaries must not reference unregistered loot");
                    return;
                }
                for (var chest : chestInfos) {
                    test.assertTrue(chest.nbt() != null && chest.nbt().getString("LootTable").equals("dinoworld:chests/" + site),
                            "Wrong chest loot inside " + site);
                }
                var ltKey = net.minecraft.resources.ResourceKey.create(Registries.LOOT_TABLE, com.dinoworldteam.dinoworld.DinoWorld.id("chests/" + site));
                test.assertTrue(world.getServer().reloadableRegistries().getLootTable(ltKey) != net.minecraft.world.level.storage.loot.LootTable.EMPTY,
                        "Missing chest loot table chests/" + site);
            });
        }
        sequence.thenExecute(() -> {
            verifyModernBuildingAndDoors(test);
            verifyMutagenFailuresAndBossSpacing(test);
        }).thenSucceed();
    }

    private static void verifyMutagenFailuresAndBossSpacing(GameTestHelper test) {
        var world = test.getLevel();
        for (int i = 0; i < 60; i++) {
            int c = com.dinoworldteam.dinoworld.splicer.DnaSplicer.rollMutagenCost(world.random);
            test.assertTrue(c >= 30 && c <= 100, "Mutagen cost must be in [30, 100], got " + c);
        }
        // Check distributed boss spacing >= 1000 blocks across grid sectors [-2..2]x[-2..2]
        var centers = new java.util.ArrayList<BlockPos>();
        for (int cx = -2; cx <= 2; cx++) {
            for (int cz = -2; cz <= 2; cz++) {
                if (cx == 0 && cz == 0) continue;
                centers.add(com.dinoworldteam.dinoworld.gameplay.TimeTravel.bossCenterForSector(cx, cz));
            }
        }
        for (int i = 0; i < centers.size(); i++) {
            for (int j = i + 1; j < centers.size(); j++) {
                double d = Math.hypot(centers.get(i).getX() - centers.get(j).getX(), centers.get(i).getZ() - centers.get(j).getZ());
                test.assertTrue(d >= 1000.0, "Expected boss centers >= 1000 blocks apart, got " + d);
            }
        }
        // Compare each failure roll against its expected outcome, independently of world RNG.
        var pos = test.absolutePos(new BlockPos(2, 2, 1));
        var analyzer = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(
                com.dinoworldteam.dinoworld.DinoWorld.id("dna_analyzer"));
        var fossil = com.dinoworldteam.dinoworld.gameplay.Expansion.item("mesozoic_fossil");
        boolean disabled = LabStorage.disableRandomFailuresForTest;
        try {
            LabStorage.disableRandomFailuresForTest = false;
            world.setBlockAndUpdate(pos, analyzer.defaultBlockState());
            var lab = (LabStorage) world.getBlockEntity(pos);
            long seed = 917324L;
            lab.seedFailureRollsForTest(seed);
            var expected = RandomSource.create(seed);
            double chance = com.dinoworldteam.dinoworld.gameplay.DinoConfig.DNA.get();
            int failures = 0;
            for (int trial = 0; trial < 50; trial++) {
                lab.clearContent();
                lab.setItem(0, new ItemStack(fossil));
                for (int tick = 0; tick < 60; tick++) lab.tick(world);
                boolean failed = expected.nextDouble() < chance;
                test.assertTrue(lab.getItem(0).isEmpty() && (failed
                        ? lab.statusCode() == 5 && lab.getItem(2).isEmpty()
                        : !lab.getItem(2).isEmpty()), "Unexpected DNA analyzer result on trial " + trial);
                if (failed) failures++;
            }
            test.assertTrue(failures > 0 && failures < 50, "Expected both DNA analyzer outcomes, got " + failures + "/50");
        } finally {
            LabStorage.disableRandomFailuresForTest = disabled;
            world.removeBlock(pos, false);
        }
    }

    private static void verifyModernBuildingAndDoors(GameTestHelper test) {
        var world = test.getLevel();
        var byId = DinoRegistry.ENTRIES.stream().collect(Collectors.toMap(e -> e.species().id(), e -> e));
        var player = GameTestPlayers.creative(test);

        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.GuidebookData.CATEGORIES.contains("building"),
                "Guidebook must contain building category");

        // 1) Verify all 14 modern blocks are registered (and not AIR)
        var newIds = java.util.List.of(
                "electric_fence_post", "electric_fence", "reinforced_observation_glass", "reinforced_glass_pane",
                "containment_concrete", "hazard_warning_block", "lab_wall_panel", "lab_floor_tile",
                "lab_light_panel", "steel_catwalk_grate", "auto_sliding_door", "modern_glass_door",
                "containment_blast_door", "quarantine_lab_door"
        );
        for (String id : newIds) {
            var blk = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id(id));
            test.assertTrue(blk != net.minecraft.world.level.block.Blocks.AIR, "Missing registered block " + id);
        }

        // 2) Electric fence connects to electric_fence_post via #minecraft:walls & shocks only wild dinos
        var fPos = test.absolutePos(new BlockPos(3, 2, 3));
        var fenceBlk = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("electric_fence"));
        var postBlk = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("electric_fence_post"));
        world.setBlockAndUpdate(fPos, fenceBlk.defaultBlockState());
        world.setBlockAndUpdate(fPos.east(), postBlk.defaultBlockState());
        var fState = world.getBlockState(fPos);
        test.assertTrue(fState.getValue(net.minecraft.world.level.block.IronBarsBlock.EAST),
                "Electric fence must snap onto adjacent Electric Fence Post");

        var wildRex = byId.get("t_rex").type().get().create(world);
        var tameRex = byId.get("t_rex").type().get().create(world);
        test.assertTrue(wildRex != null && tameRex != null, "Expected t_rex instances");
        wildRex.setPos(fPos.getX() + 0.5, fPos.getY(), fPos.getZ() + 0.5);
        tameRex.setPos(fPos.getX() + 0.5, fPos.getY(), fPos.getZ() + 0.5);
        tameRex.bond(player);
        world.addFreshEntity(wildRex);
        world.addFreshEntity(tameRex);
        float wildBefore = wildRex.getHealth();
        float tameBefore = tameRex.getHealth();
        fState.entityInside(world, fPos, wildRex);
        fState.entityInside(world, fPos, tameRex);
        test.assertTrue(wildRex.getHealth() < wildBefore, "Electric fence must shock untamed wild dinosaurs");
        test.assertTrue(tameRex.getHealth() == tameBefore, "Electric fence must not damage tamed dinosaurs");
        wildRex.discard();
        tameRex.discard();

        // 3) Automatic Sliding Lab Door: proximity open & auto-close after player moves away
        var autoPos = test.absolutePos(new BlockPos(1, 2, 3));
        var autoBlk = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("auto_sliding_door"));
        var lowerAuto = autoBlk.defaultBlockState()
                .setValue(net.minecraft.world.level.block.DoorBlock.FACING, Direction.NORTH)
                .setValue(net.minecraft.world.level.block.DoorBlock.HALF, net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER);
        world.setBlockAndUpdate(autoPos, lowerAuto);
        world.setBlockAndUpdate(autoPos.above(), lowerAuto.setValue(net.minecraft.world.level.block.DoorBlock.HALF, net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER));
        var autoBe = (com.dinoworldteam.dinoworld.gameplay.ModernArchitecture.AutoDoorEntity) world.getBlockEntity(autoPos);
        test.assertTrue(autoBe != null, "Expected AutoDoorEntity on auto_sliding_door lower half");

        player.setPos(autoPos.getX() + 0.5, autoPos.getY(), autoPos.getZ() + 1.5);
        autoBe.stepProximity(world, autoPos, world.getBlockState(autoPos));
        var openedAuto = world.getBlockState(autoPos);
        test.assertTrue(openedAuto.getValue(net.minecraft.world.level.block.DoorBlock.OPEN)
                        && openedAuto.getCollisionShape(world, autoPos).isEmpty(),
                "Auto sliding door must open and have empty collision when player is nearby");

        player.setPos(autoPos.getX() + 24.0, autoPos.getY(), autoPos.getZ() + 24.0);
        for (int step = 0; step < 5; step++) {
            autoBe.stepProximity(world, autoPos, world.getBlockState(autoPos));
        }
        test.assertTrue(!world.getBlockState(autoPos).getValue(net.minecraft.world.level.block.DoorBlock.OPEN),
                "Auto sliding door must close automatically once player moves away");

        // 4) Manual toggle & collision checks on Blast Door, Modern Glass Door & Quarantine Lab Door
        for (String doorId : java.util.List.of("containment_blast_door", "modern_glass_door", "quarantine_lab_door")) {
            var dPos = test.absolutePos(new BlockPos(2, 2, 4));
            var dBlk = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id(doorId));
            var dLo = dBlk.defaultBlockState().setValue(net.minecraft.world.level.block.DoorBlock.HALF, net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER);
            world.setBlockAndUpdate(dPos, dLo);
            world.setBlockAndUpdate(dPos.above(), dLo.setValue(net.minecraft.world.level.block.DoorBlock.HALF, net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER));
            test.assertTrue(!world.getBlockState(dPos).getCollisionShape(world, dPos).isEmpty(), doorId + " closed must have solid collision");
            world.getBlockState(dPos).useWithoutItem(world, player, new BlockHitResult(Vec3.atCenterOf(dPos), Direction.NORTH, dPos, false));
            test.assertTrue(world.getBlockState(dPos).getValue(net.minecraft.world.level.block.DoorBlock.OPEN), doorId + " must toggle OPEN on click");
            if (doorId.equals("containment_blast_door")) {
                test.assertTrue(world.getBlockState(dPos).getCollisionShape(world, dPos).isEmpty(), "Open blast door must have empty collision");
            }
            world.removeBlock(dPos, false);
        }
    }

    @GameTest(batch="species",template="empty")
    public static void verifyExplorationSystems(GameTestHelper test) {
        var world = test.getLevel();
        var byId = DinoRegistry.ENTRIES.stream().collect(Collectors.toMap(e -> e.species().id(), e -> e));
        var survivalPlayer = test.makeMockPlayer(GameType.SURVIVAL);
        survivalPlayer.setPos(test.absolutePos(new BlockPos(2, 2, 2)).getCenter());

        // 0) Verify all 6 exploration blocks and 13 exploration items are registered
        for (String id : java.util.List.of(
                "wild_dino_nest", "ancient_trap_plate", "tyrant_skull_trophy", "mammoth_tusk_trophy",
                "fossil_display_pedestal", "paleontologist_desk",
                "paleo_binoculars", "dino_cryo_pod", "dino_tracker_collar", "archaeology_brush", "fossil_pickaxe",
                "dino_hide_helmet", "dino_hide_chestplate", "dino_hide_leggings", "dino_hide_boots",
                "mammoth_fur_helmet", "mammoth_fur_chestplate", "mammoth_fur_leggings", "mammoth_fur_boots")) {
            test.assertTrue(com.dinoworldteam.dinoworld.gameplay.Expansion.item(id) != net.minecraft.world.item.Items.AIR,
                    "Missing exploration registration: " + id);
        }

        // 1) Wild Dino Nest harvest + nearby adult aggro (run before creating MockServerPlayer so GeckoLib anim packet isn't sent to mock client)
        var nestPos = test.absolutePos(new BlockPos(4, 2, 2));
        var nestBlk = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("wild_dino_nest"));
        world.setBlockAndUpdate(nestPos, nestBlk.defaultBlockState());
        var wildAdult = byId.get("t_rex").type().get().create(world);
        test.assertTrue(wildAdult != null, "Expected adult t_rex");
        wildAdult.setPos(nestPos.getX() + 3.5, nestPos.getY(), nestPos.getZ() + 0.5);
        world.addFreshEntity(wildAdult);
        world.getBlockState(nestPos).useWithoutItem(world, survivalPlayer, new BlockHitResult(Vec3.atCenterOf(nestPos), Direction.UP, nestPos, false));
        test.assertTrue(world.getBlockState(nestPos).getValue(com.dinoworldteam.dinoworld.gameplay.ExplorationSites.HARVESTED),
                "Wild dino nest must mark HARVESTED=true after harvest");
        test.assertTrue(wildAdult.getTarget() == survivalPlayer, "Harvesting wild nest must aggro nearby wild adult dinosaur");
        wildAdult.discard();
        world.removeBlock(nestPos, false);

        var player = GameTestPlayers.creative(test);
        player.setPos(test.absolutePos(new BlockPos(2, 2, 2)).getCenter());

        // 2) Ancient Trap Plate trigger
        var trapPos = test.absolutePos(new BlockPos(5, 2, 2));
        float hpBefore = survivalPlayer.getHealth();
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationSites.triggerAncientTrap(world, trapPos, survivalPlayer),
                "Ancient trap plate must trigger on survival player");
        test.assertTrue(survivalPlayer.getHealth() < hpBefore
                        && survivalPlayer.hasEffect(net.minecraft.world.effect.MobEffects.MOVEMENT_SLOWDOWN)
                        && survivalPlayer.hasEffect(net.minecraft.world.effect.MobEffects.POISON),
                "Ancient trap plate must deal damage and inflict Slowness + Poison");

        // 3) Boss Trophy drops, Trophy Aura + Incubator Bonus, Pedestal & Paleontologist Barter
        var tyrantBoss = com.dinoworldteam.dinoworld.gameplay.TimeTravel.TYRANT.get().create(world);
        var mammothBoss = com.dinoworldteam.dinoworld.gameplay.TimeTravel.ALPHA.get().create(world);
        test.assertTrue(tyrantBoss != null && mammothBoss != null, "Expected EraBoss instances");
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationSites.bossTrophyDrop(tyrantBoss)
                        .is(com.dinoworldteam.dinoworld.gameplay.Expansion.item("tyrant_skull_trophy")),
                "Tyrant boss must drop tyrant_skull_trophy");
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationSites.bossTrophyDrop(mammothBoss)
                        .is(com.dinoworldteam.dinoworld.gameplay.Expansion.item("mammoth_tusk_trophy")),
                "Alpha Mammoth boss must drop mammoth_tusk_trophy");
        tyrantBoss.discard();
        mammothBoss.discard();

        var trophyPos = test.absolutePos(new BlockPos(2, 2, 5));
        var incPos = test.absolutePos(new BlockPos(4, 2, 5));
        world.setBlockAndUpdate(trophyPos, net.minecraft.core.registries.BuiltInRegistries.BLOCK
                .get(com.dinoworldteam.dinoworld.DinoWorld.id("tyrant_skull_trophy")).defaultBlockState());
        world.setBlockAndUpdate(incPos, net.minecraft.core.registries.BuiltInRegistries.BLOCK
                .get(com.dinoworldteam.dinoworld.DinoWorld.id("egg_incubator")).defaultBlockState());
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationSites.hasTrophyAura(world, incPos)
                        && com.dinoworldteam.dinoworld.gameplay.ExplorationSites.incubatorBonusTemp(world, incPos) == 6
                        && com.dinoworldteam.dinoworld.gameplay.ExplorationSites.incubatorFailMultiplier(world, incPos) == 0.5,
                "Trophy aura must warm incubator and halve failure risk");

        var tamedPet = byId.get("triceratops").type().get().create(world);
        test.assertTrue(tamedPet != null, "Expected triceratops");
        tamedPet.bond(player);
        tamedPet.setHealth(Math.max(1.0f, tamedPet.getMaxHealth() - 5.0f));
        tamedPet.setPos(trophyPos.getX() + 2.0, trophyPos.getY(), trophyPos.getZ() + 0.5);
        world.addFreshEntity(tamedPet);
        float petHpBefore = tamedPet.getHealth();
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationSites.applyTrophyAuraTick(world, trophyPos, 16) >= 1
                        && tamedPet.getHealth() > petHpBefore,
                "Trophy aura tick must heal nearby tamed dinosaurs");
        world.removeBlock(incPos, false);
        world.removeBlock(trophyPos, false);

        var pedPos = test.absolutePos(new BlockPos(3, 2, 5));
        world.setBlockAndUpdate(pedPos, net.minecraft.core.registries.BuiltInRegistries.BLOCK
                .get(com.dinoworldteam.dinoworld.DinoWorld.id("fossil_display_pedestal")).defaultBlockState());
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("mesozoic_fossil")));
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationSites.placeOrTakePedestal(world, pedPos, player, InteractionHand.MAIN_HAND),
                "Pedestal must accept fossil display specimen");
        test.assertTrue(world.getBlockState(pedPos).getValue(com.dinoworldteam.dinoworld.gameplay.ExplorationSites.SPECIMEN) > 0
                        && com.dinoworldteam.dinoworld.gameplay.ExplorationSites.getPedestalItem(world, pedPos)
                        .is(com.dinoworldteam.dinoworld.gameplay.Expansion.item("mesozoic_fossil")),
                "Pedestal must store and show specimen state");
        player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationSites.placeOrTakePedestal(world, pedPos, player, InteractionHand.MAIN_HAND),
                "Pedestal must return displayed specimen on empty-hand click");
        world.removeBlock(pedPos, false);

        var barterReward = com.dinoworldteam.dinoworld.gameplay.ExplorationSites.barterFossils(
                player, new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("mesozoic_fossil"), 8));
        test.assertTrue(barterReward.is(com.dinoworldteam.dinoworld.gameplay.Expansion.item("dino_cryo_pod")),
                "Paleontologist barter for 8 fossils must yield dino_cryo_pod");

        // 4) Rare Wild Variants (Alpha / Albino) + Paleo Binoculars Milestones
        var variantDino = byId.get("velociraptor").type().get().create(world);
        test.assertTrue(variantDino != null, "Expected velociraptor");
        double baseHp = variantDino.getMaxHealth();
        com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.assignVariant(variantDino, "alpha");
        test.assertTrue("alpha".equals(com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.getVariant(variantDino))
                        && variantDino.getMaxHealth() > baseHp,
                "Alpha variant must boost max health");
        com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.assignVariant(variantDino, "albino");
        test.assertTrue("albino".equals(com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.getVariant(variantDino)),
                "Albino variant assignment must persist");
        variantDino.discard();

        player.getInventory().clearContent();
        for (String spId : java.util.List.of("dodo", "stegosaurus", "parasauralophus", "ankylosaurus", "pteranodon")) {
            var e = byId.get(spId);
            if (e == null) continue;
            var target = e.type().get().create(world);
            test.assertTrue(target != null, "Expected scan species " + spId);
            var res = com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.scanTarget(player, target);
            test.assertTrue(res.hit() && res.newlyDiscovered(), "Scan must record " + spId);
            target.discard();
        }
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.discoveredCount(player) == 5,
                "Expected 5 discovered species after scanning 5");
        test.assertTrue(player.getInventory().contains(new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("apex_tranq_dart"))),
                "5-species discovery milestone must award apex_tranq_dart");

        // 5) Cryo-Pod, Tracker Collar, Archaeology Brush, Blizzard Armor & Micro-Meteor Hazard
        var podStack = new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("dino_cryo_pod"));
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.captureEntity(podStack, player, tamedPet)
                        && com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.hasStoredEntity(podStack),
                "Cryo-Pod must capture tamed dinosaur");
        var releasePos = test.absolutePos(new BlockPos(4, 2, 4));
        var released = com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.releaseEntity(podStack, world, releasePos);
        test.assertTrue(released != null
                        && !com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.hasStoredEntity(podStack),
                "Cryo-Pod must release stored dinosaur and clear pod");

        var collarStack = new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("dino_tracker_collar"));
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.tagTrackedDino(collarStack, player, released)
                        && com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.isTrackedDino(released),
                "Tracker collar must mark tamed dinosaur");
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.locateTrackedDinos(world, player).contains(released),
                "locateTrackedDinos must find tagged pet");
        released.discard();

        var sandPos = test.absolutePos(new BlockPos(5, 2, 5));
        world.setBlockAndUpdate(sandPos, net.minecraft.world.level.block.Blocks.SAND.defaultBlockState());
        com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.forceBonusDropForTest = true;
        try {
            var brushed = com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.brushBlock(
                    new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("archaeology_brush")),
                    world, player, sandPos);
            test.assertTrue(!brushed.isEmpty(), "Archaeology brush must recover fossil drop from sand");
        } finally {
            com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.forceBonusDropForTest = false;
            world.removeBlock(sandPos, false);
        }

        player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.HEAD,
                new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("mammoth_fur_helmet")));
        player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.CHEST,
                new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("mammoth_fur_chestplate")));
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.countMammothFurPieces(player) == 2
                        && com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.isProtectedFromBlizzard(player),
                "2+ Mammoth Fur armor pieces must protect from Ice Age blizzard");
        player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.LEGS,
                new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("dino_hide_leggings")));
        player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.FEET,
                new ItemStack(com.dinoworldteam.dinoworld.gameplay.Expansion.item("dino_hide_boots")));
        test.assertTrue(com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.countDinoHidePieces(player) == 2,
                "Expected 2 Dino-Hide armor pieces equipped");

        var meteorNear = test.absolutePos(new BlockPos(6, 2, 6));
        var impactPos = com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.triggerDinosaurEraHazard(world, player, meteorNear);
        test.assertTrue(impactPos != null && world.getBlockState(impactPos).is(
                        net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("meteorite_rock"))),
                "Dinosaur Era micro-meteor hazard must deposit meteorite_rock");
        if (impactPos != null) world.removeBlock(impactPos, false);

        test.succeed();
    }
}