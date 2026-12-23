package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.dinoworldteam.dinoworld.test.GameTestPlayers;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.fabricmc.fabric.api.transfer.v1.item.ItemStorage;
import net.fabricmc.fabric.api.transfer.v1.item.ItemVariant;
import net.fabricmc.fabric.api.transfer.v1.storage.Storage;
import net.fabricmc.fabric.api.transfer.v1.transaction.Transaction;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Skeleton;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

public class KeeperQolGameTests implements FabricGameTest {

    private static Block block(String id) {
        return BuiltInRegistries.BLOCK.get(DinoWorld.id(id));
    }

    private static DinoRegistry.Entry species(String id) {
        return DinoRegistry.ENTRIES.stream()
                .filter(e -> e.species().id().equals(id))
                .findFirst()
                .orElseThrow();
    }

    private static ServerPlayer survival(GameTestHelper t) {
        return GameTestPlayers.join(t, GameType.SURVIVAL);
    }

    private static Dinosaur spawnAdult(ServerLevel world, String speciesId, BlockPos pos) {
        Dinosaur d = species(speciesId).type().get().create(world);
        d.moveTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, 0.0f, 0.0f);
        world.addFreshEntity(d);
        return d;
    }

    @GameTest(template = "dinoworld:empty")
    public void dnaSyringeLiveExtractionAndCooldown(GameTestHelper t) {
        ServerLevel world = t.getLevel();
        ServerPlayer player = survival(t);
        BlockPos pos = t.absolutePos(new BlockPos(2, 2, 2));

        Dinosaur wild = spawnAdult(world, "triceratops", pos);
        ItemStack syringe = new ItemStack(Expansion.item("dna_syringe"));
        player.setItemInHand(InteractionHand.MAIN_HAND, syringe);

        // Unsedated wild adult must be rejected.
        ItemStack denied = KeeperGear.extractLiveDna(player, wild, syringe, InteractionHand.MAIN_HAND);
        t.assertTrue(denied.isEmpty(), "Unsedated wild dinosaur must not allow live DNA extraction");

        // Sedate wild adult -> extraction succeeds.
        for (int i = 0; i < 4; i++) Care.dart(wild, false);
        t.assertTrue(Care.asleep(wild), "Triceratops should be sedated before sampling");
        ItemStack sampled = KeeperGear.extractLiveDna(player, wild, syringe, InteractionHand.MAIN_HAND);
        t.assertTrue(sampled.is(species("triceratops").dna().get()), "Expected triceratops_dna from sedated wild extraction");
        t.assertTrue(KeeperGear.remainingDnaCooldown(wild) > 0L, "Live DNA cooldown must be active after extraction");

        // Immediate second attempt on same entity must be rejected.
        ItemStack onCooldown = KeeperGear.extractLiveDna(player, wild, syringe, InteractionHand.MAIN_HAND);
        t.assertTrue(onCooldown.isEmpty(), "Cooldown must prevent immediate repeat extraction");

        // Tamed owned adult works without sedation.
        Dinosaur pet = spawnAdult(world, "dodo", pos.east(2));
        pet.bond(player);
        ItemStack petDna = KeeperGear.extractLiveDna(player, pet, syringe, InteractionHand.MAIN_HAND);
        t.assertTrue(petDna.is(species("dodo").dna().get()), "Tamed owned adult must allow live DNA extraction without sedation");

        t.succeed();
    }

    @GameTest(template = "dinoworld:empty")
    public void whistleModesGuardCombatAndRecall(GameTestHelper t) {
        ServerLevel world = t.getLevel();
        ServerPlayer player = survival(t);
        BlockPos base = t.absolutePos(new BlockPos(2, 2, 2));
        player.moveTo(base.getX() + 0.5, base.getY(), base.getZ() + 0.5, 0.0f, 0.0f);

        Dinosaur raptor = spawnAdult(world, "velociraptor", base.east(2));
        raptor.bond(player);
        raptor.setBehaviorMode(Dinosaur.BehaviorMode.WANDER);

        // Cycle 4 modes in exact order: WANDER -> FOLLOW -> STAY -> GUARD -> WANDER.
        t.assertTrue(raptor.cycleBehaviorMode() == Dinosaur.BehaviorMode.FOLLOW, "Expected FOLLOW");
        t.assertTrue(raptor.cycleBehaviorMode() == Dinosaur.BehaviorMode.STAY, "Expected STAY");
        t.assertTrue(raptor.sitting(), "STAY mode must mark sitting() == true");
        t.assertTrue(raptor.cycleBehaviorMode() == Dinosaur.BehaviorMode.GUARD, "Expected GUARD");
        t.assertTrue(!raptor.sitting() && DinoPersistentData.get(raptor).getBoolean("Following"),
                "GUARD mode must be standing and following");
        t.assertTrue(raptor.cycleBehaviorMode() == Dinosaur.BehaviorMode.WANDER, "Expected cycle wrap to WANDER");

        // Recall ignores STAY pets and switches WANDER pets to FOLLOW.
        Dinosaur stayPet = spawnAdult(world, "dodo", base.north(2));
        stayPet.bond(player);
        stayPet.setBehaviorMode(Dinosaur.BehaviorMode.STAY);

        int recalled = KeeperGear.recallOwnedDinosaurs(world, player, 24.0);
        t.assertTrue(recalled == 1, "Recall must affect 1 non-STAY pet, got " + recalled);
        t.assertTrue(raptor.behaviorMode() == Dinosaur.BehaviorMode.FOLLOW, "Recalled WANDER pet should switch to FOLLOW");
        t.assertTrue(stayPet.behaviorMode() == Dinosaur.BehaviorMode.STAY, "STAY pet must not be disturbed by recall");

        // Broadcast group mode sets all nearby owned pets to GUARD.
        int updated = KeeperGear.broadcastGroupMode(world, player, Dinosaur.BehaviorMode.GUARD, 24.0);
        t.assertTrue(updated == 2, "Broadcast must update both owned pets, got " + updated);
        t.assertTrue(raptor.behaviorMode() == Dinosaur.BehaviorMode.GUARD && stayPet.behaviorMode() == Dinosaur.BehaviorMode.GUARD,
                "Both pets should now be in GUARD mode");

        // Guard mode combat check: when owner is hurt by an attacker, GUARD dino targets the attacker.
        Zombie attacker = EntityType.ZOMBIE.create(world);
        attacker.moveTo(base.getX() + 2.5, base.getY(), base.getZ() + 0.5, 0.0f, 0.0f);
        world.addFreshEntity(attacker);
        player.setLastHurtByMob(attacker);
        raptor.tickTargetSelector();
        t.assertTrue(raptor.getTarget() == attacker, "GUARD dinosaur must target attacker hurting its owner");

        t.succeed();
    }

    @GameTest(template = "dinoworld:empty")
    public void medkitHealStimulantWakeAndRationHeal(GameTestHelper t) {
        ServerLevel world = t.getLevel();
        ServerPlayer player = survival(t);
        BlockPos base = t.absolutePos(new BlockPos(2, 2, 2));

        // 1) Medkit heals injured & poisoned dino, cures Poison, and boosts Friendliness.
        Dinosaur trike = spawnAdult(world, "triceratops", base);
        trike.bond(player);
        trike.setHealth(10.0f);
        trike.addEffect(new MobEffectInstance(MobEffects.POISON, 200, 0));
        int bondBefore = trike.friendliness();
        Care.changeFriendliness(trike, -20);
        int loweredBond = trike.friendliness();

        boolean healed = KeeperGear.healDinosaur(player, trike);
        t.assertTrue(healed, "Medkit must heal injured dinosaur");
        t.assertTrue(trike.getHealth() >= 22.0f, "Medkit must heal at least 35% max HP (min 12 HP)");
        t.assertTrue(!trike.hasEffect(MobEffects.POISON), "Medkit must cure Poison");
        t.assertTrue(trike.friendliness() > loweredBond && bondBefore >= loweredBond, "Medkit must raise Friendliness");

        // 2) Stimulant wakes sedated dinosaur, clears Torpor, and restores Thirst.
        Dinosaur rex = spawnAdult(world, "t_rex", base.east(3));
        for (int i = 0; i < 4; i++) Care.dart(rex, false);
        Care.change(rex, "Thirst", -40);
        int thirstBefore = Care.stat(rex, "Thirst");
        t.assertTrue(Care.asleep(rex) && rex.isNoAi(), "T. rex must start sedated");

        boolean woke = KeeperGear.wakeDinosaur(player, rex);
        t.assertTrue(woke, "Stimulant must wake sedated dinosaur");
        t.assertTrue(!Care.asleep(rex) && !rex.isNoAi(), "Stimulant must clear sedation and restore AI");
        t.assertTrue(DinoPersistentData.get(rex).getInt("Torpor") == 0, "Stimulant must clear Torpor");
        t.assertTrue(Care.stat(rex, "Thirst") > thirstBefore, "Stimulant must restore Thirst");
        t.assertTrue(rex.hasEffect(MobEffects.MOVEMENT_SPEED), "Stimulant must apply brief Speed boost");

        // 3) Synthesized Ration heals >= 12% max HP (min 4 HP) for owned pets.
        Dinosaur rationPet = spawnAdult(world, "triceratops", base.north(3));
        rationPet.bond(player);
        rationPet.setHealth(10.0f);
        Care.change(rationPet, "Hunger", -50);
        ItemStack ration = new ItemStack(Expansion.item("herbivore_ration"));
        player.setItemInHand(InteractionHand.MAIN_HAND, ration);
        rationPet.interact(player, InteractionHand.MAIN_HAND);
        float expectedMin = 10.0f + Math.max(4.0f, rationPet.getMaxHealth() * 0.12f) - 0.1f;
        t.assertTrue(rationPet.getHealth() >= expectedMin,
                "Synthesized ration must heal >= 12% max HP on owned pet, got " + rationPet.getHealth());

        t.succeed();
    }

    @GameTest(template = "dinoworld:empty")
    public void mountedAttackAndRoar(GameTestHelper t) {
        ServerLevel world = t.getLevel();
        ServerPlayer player = survival(t);
        BlockPos base = t.absolutePos(new BlockPos(3, 2, 3));

        Dinosaur rex = spawnAdult(world, "t_rex", base);
        rex.bond(player);
        rex.setSaddled(true, Expansion.item("dino_saddle"));
        rex.setYRot(0.0f); // Facing +Z (South)
        player.moveTo(base.getX() + 0.5, base.getY(), base.getZ() + 0.5, 0.0f, 0.0f);
        player.startRiding(rex, true);

        // Place target Zombie directly in front (+Z) of the mounted T. rex.
        Zombie frontTarget = EntityType.ZOMBIE.create(world);
        frontTarget.moveTo(base.getX() + 0.5, base.getY(), base.getZ() + 3.0, 0.0f, 0.0f);
        world.addFreshEntity(frontTarget);
        float zHpBefore = frontTarget.getHealth();

        boolean attacked = rex.performMountedAttack(player);
        t.assertTrue(attacked, "Mounted attack must execute for controlling owner");
        t.assertTrue(frontTarget.getHealth() < zHpBefore, "Mounted attack must damage hostile mob in front cone");
        t.assertTrue(!rex.performMountedAttack(player), "Mounted attack cooldown must block immediate second hit");

        // Place smaller mob nearby to verify Mounted Roar intimidation (Weakness).
        Skeleton bystander = EntityType.SKELETON.create(world);
        bystander.moveTo(base.getX() + 4.0, base.getY(), base.getZ() + 0.5, 0.0f, 0.0f);
        world.addFreshEntity(bystander);

        boolean roared = rex.performMountedRoar(player);
        t.assertTrue(roared, "Mounted roar must execute for controlling owner");
        t.assertTrue(bystander.hasEffect(MobEffects.WEAKNESS), "Mounted roar must intimidate nearby smaller mob with Weakness");
        t.assertTrue(!rex.performMountedRoar(player), "Mounted roar cooldown must block immediate second roar");

        player.stopRiding();
        t.succeed();
    }

    @GameTest(template = "dinoworld:empty")
    public void labHopperWorldlyAutomationAndCapability(GameTestHelper t) {
        ServerLevel world = t.getLevel();
        BlockPos feederPos = t.absolutePos(new BlockPos(1, 2, 1));
        BlockPos analyzerPos = t.absolutePos(new BlockPos(3, 2, 1));
        BlockPos hybridPos = t.absolutePos(new BlockPos(5, 2, 1));

        // 1) Feeder: insert food from TOP via Fabric Transfer API ItemStorage.SIDED, deny non-food.
        world.setBlockAndUpdate(feederPos, block("feeder").defaultBlockState());
        Storage<ItemVariant> feederTop = ItemStorage.SIDED.find(world, feederPos, Direction.UP);
        t.assertTrue(feederTop != null, "Feeder must expose Fabric ItemStorage.SIDED on UP");
        try (Transaction tx = Transaction.openOuter()) {
            long rejected = feederTop.insert(ItemVariant.of(Items.COBBLESTONE), 1, tx);
            t.assertTrue(rejected == 0, "Feeder hopper must reject non-food items");
            long inserted = feederTop.insert(ItemVariant.of(Expansion.item("carnivore_ration")), 3, tx);
            t.assertTrue(inserted == 3, "Feeder hopper must accept carnivore_ration");
            tx.commit();
        }
        LabStorage feederBe = (LabStorage) world.getBlockEntity(feederPos);
        t.assertTrue(feederBe.getItem(0).is(Expansion.item("carnivore_ration")) && feederBe.getItem(0).getCount() == 3,
                "Feeder slot 0 must contain inserted rations");

        // 2) DNA Analyzer: insert fossil from TOP, egg from SIDE, extract finished output ONLY from DOWN.
        world.setBlockAndUpdate(analyzerPos, block("dna_analyzer").defaultBlockState());
        Storage<ItemVariant> analyzerTop = ItemStorage.SIDED.find(world, analyzerPos, Direction.UP);
        Storage<ItemVariant> analyzerSide = ItemStorage.SIDED.find(world, analyzerPos, Direction.NORTH);
        Storage<ItemVariant> analyzerBottom = ItemStorage.SIDED.find(world, analyzerPos, Direction.DOWN);
        t.assertTrue(analyzerTop != null && analyzerSide != null && analyzerBottom != null,
                "DNA Analyzer must expose directional ItemStorage.SIDED storage");

        try (Transaction tx = Transaction.openOuter()) {
            long fossilIn = analyzerTop.insert(ItemVariant.of(Expansion.item("mesozoic_fossil")), 1, tx);
            long eggIn = analyzerSide.insert(ItemVariant.of(Items.EGG), 1, tx);
            t.assertTrue(fossilIn == 1, "DNA Analyzer UP must accept mesozoic_fossil into slot 0");
            t.assertTrue(eggIn == 1, "DNA Analyzer SIDE must accept chicken egg into slot 1");
            tx.commit();
        }

        LabStorage analyzerBe = (LabStorage) world.getBlockEntity(analyzerPos);
        analyzerBe.setItem(2, new ItemStack(species("dodo").dna().get(), 1));
        try (Transaction tx = Transaction.openOuter()) {
            long dnaOut = analyzerBottom.extract(ItemVariant.of(species("dodo").dna().get()), 1, tx);
            long fossilOut = analyzerBottom.extract(ItemVariant.of(Expansion.item("mesozoic_fossil")), 1, tx);
            t.assertTrue(dnaOut == 1, "DNA Analyzer DOWN must extract finished output from slot 2");
            t.assertTrue(fossilOut == 0, "DNA Analyzer DOWN must not extract raw input from slot 0");
            tx.commit();
        }
        t.assertTrue(analyzerBe.getItem(0).is(Expansion.item("mesozoic_fossil")),
                "DNA Analyzer DOWN must leave raw input in slot 0");

        // 3) Hybrid Splicing Chamber: accepts mutagen from SIDE and parent DNA from TOP.
        world.setBlockAndUpdate(hybridPos, block("hybrid_splicing_chamber").defaultBlockState());
        LabStorage hybridBe = (LabStorage) world.getBlockEntity(hybridPos);
        t.assertTrue(hybridBe.canPlaceItemThroughFace(2, new ItemStack(Expansion.item("mutagen_dna")), Direction.EAST),
                "Hybrid chamber SIDE must accept mutagen_dna in slot 2");
        t.assertTrue(hybridBe.canPlaceItemThroughFace(0, new ItemStack(species("t_rex").dna().get()), Direction.UP),
                "Hybrid chamber UP must accept parent DNA in slot 0");
        t.assertTrue(hybridBe.canTakeItemThroughFace(3, new ItemStack(species("indominus_rex").embryo().get()), Direction.DOWN),
                "Hybrid chamber DOWN must allow extracting hybrid embryo from slot 3");

        t.succeed();
    }

    @GameTest(template = "dinoworld:empty")
    public void cryoPodAquaticWaterRelease(GameTestHelper t) {
        ServerLevel world = t.getLevel();
        ServerPlayer player = survival(t);
        BlockPos poolOrigin = t.absolutePos(new BlockPos(2, 2, 2));

        // Build a 3x3x2 water pool.
        for (int dx = 0; dx < 3; dx++) {
            for (int dz = 0; dz < 3; dz++) {
                world.setBlockAndUpdate(poolOrigin.offset(dx, 0, dz), Blocks.WATER.defaultBlockState());
                world.setBlockAndUpdate(poolOrigin.offset(dx, 1, dz), Blocks.WATER.defaultBlockState());
            }
        }

        BlockPos center = poolOrigin.offset(1, 0, 1);
        Dinosaur swimmer = spawnAdult(world, "plesiosaurus", center);
        swimmer.bond(player);
        boolean wasFemale = swimmer.female();

        ItemStack pod = new ItemStack(Expansion.item("dino_cryo_pod"));
        t.assertTrue(ExplorationGearAndHazards.captureEntity(pod, player, swimmer), "Cryo-Pod must capture tamed aquatic dino");
        t.assertTrue(ExplorationGearAndHazards.hasStoredEntity(pod), "Cryo-Pod must store captured entity");
        var customTag = pod.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
        t.assertTrue(customTag.contains("dw_pod_female") && customTag.getBoolean("dw_pod_female") == wasFemale,
                "Cryo-Pod must preserve creature gender metadata");

        // Release via useOn against a water block (aquatic release).
        player.setItemInHand(InteractionHand.MAIN_HAND, pod);
        BlockPos waterSurface = poolOrigin.offset(1, 1, 1);
        var hit = new BlockHitResult(Vec3.atCenterOf(waterSurface), Direction.UP, waterSurface, false);
        var ctx = new UseOnContext(world, player, InteractionHand.MAIN_HAND, pod, hit);
        var res = pod.getItem().useOn(ctx);
        t.assertTrue(res.consumesAction(), "Cryo-Pod useOn water must succeed");
        t.assertTrue(!ExplorationGearAndHazards.hasStoredEntity(pod), "Cryo-Pod must be empty after release");

        var released = world.getEntitiesOfClass(Dinosaur.class,
                new AABB(waterSurface).inflate(4),
                d -> d.isAlive() && d.species().id().equals("plesiosaurus"));
        t.assertTrue(!released.isEmpty(), "Released aquatic dinosaur must be alive in the water pool");

        t.succeed();
    }

    @GameTest(template = "dinoworld:empty")
    public void variantGeneticsAndAdvancementRewards(GameTestHelper t) {
        ServerLevel world = t.getLevel();
        BlockPos base = t.absolutePos(new BlockPos(2, 2, 2));

        Dinosaur mother = spawnAdult(world, "velociraptor", base);
        Dinosaur father = spawnAdult(world, "velociraptor", base.east(2));
        double baseArmor = mother.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR);
        double baseSpeed = father.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.MOVEMENT_SPEED);

        WildVariantsAndScanner.assignVariant(mother, WildVariantsAndScanner.VARIANT_MELANISTIC);
        WildVariantsAndScanner.assignVariant(father, WildVariantsAndScanner.VARIANT_ALBINO);
        t.assertTrue(mother.rareMorph() && father.rareMorph(), "Albino and Melanistic must activate rareMorph texture");
        t.assertTrue(mother.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR) > baseArmor,
                "Melanistic must boost armor");
        t.assertTrue(father.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.MOVEMENT_SPEED) > baseSpeed,
                "Albino must boost speed");

        boolean sawInheritedVariant = false;
        boolean sawInheritedRare = false;
        for (int i = 0; i < 20; i++) {
            ItemStack egg = new ItemStack(species("velociraptor").naturalEgg().get());
            WildVariantsAndScanner.writeOffspringGenetics(egg, mother, father, world.random);
            Dinosaur baby = species("velociraptor").type().get().create(world);
            baby.hatch();
            WildVariantsAndScanner.applyHatchedGenetics(baby, egg, world.random);
            if (!WildVariantsAndScanner.VARIANT_NORMAL.equals(WildVariantsAndScanner.getVariant(baby))) {
                sawInheritedVariant = true;
            }
            if (baby.rareMorph()) {
                sawInheritedRare = true;
            }
        }
        t.assertTrue(sawInheritedVariant && sawInheritedRare, "Offspring must inherit rare variant and morph genetics from rare parents");

        int rewardedCount = 0;
        for (var holder : world.getServer().getAdvancements().getAllAdvancements()) {
            var loc = holder.id();
            if (!loc.getNamespace().equals(DinoWorld.ID)) continue;
            if (!loc.getPath().equals("prehistoric_journey") && !loc.getPath().startsWith("prehistoric_journey/")) continue;
            var rewards = holder.value().rewards();
            t.assertTrue(rewards.experience() > 0 && !rewards.loot().isEmpty(),
                    "Advancement " + loc + " must have both XP and loot rewards");
            rewardedCount++;
        }
        t.assertTrue(rewardedCount == 25, "Expected 25 rewarded prehistoric_journey advancements, got " + rewardedCount);

        t.succeed();
    }

    @GameTest(template = "dinoworld:empty")
    public void dailyContractVillagerTradesAndVanillaLoot(GameTestHelper t) {
        ServerLevel world = t.getLevel();
        ServerPlayer player = survival(t);
        BlockPos base = t.absolutePos(new BlockPos(2, 2, 2));

        var initialTarget = ExplorationSites.getDailyContractSpecies(world, player);
        t.assertTrue(initialTarget != null && initialTarget.species().hybrid() == null, "Daily contract must select a natural species");
        t.assertTrue(ExplorationSites.rerollDailyContract(world, player), "First daily reroll must succeed");
        t.assertTrue(!ExplorationSites.rerollDailyContract(world, player), "Second reroll on same day must be blocked");

        var target = ExplorationSites.getDailyContractSpecies(world, player);
        Dinosaur subject = spawnAdult(world, target.species().id(), base);
        subject.bond(player);
        ItemStack syringe = new ItemStack(Expansion.item("dna_syringe"));
        player.setItemInHand(InteractionHand.MAIN_HAND, syringe);
        ItemStack dna = KeeperGear.extractLiveDna(player, subject, syringe, InteractionHand.MAIN_HAND);
        t.assertTrue(dna.is(target.dna().get()), "Live extraction must yield contract species DNA");

        player.getInventory().clearContent();
        boolean done = ExplorationSites.submitDailyContract(world, player, dna);
        t.assertTrue(done && ExplorationSites.hasCompletedDailyContract(world, player), "Daily contract must complete on matching DNA");
        t.assertTrue(player.getInventory().contains(new ItemStack(Expansion.item("mutagen_dna")))
                        && player.getInventory().contains(new ItemStack(Expansion.item("dino_medkit")))
                        && player.getInventory().contains(new ItemStack(Items.EMERALD)),
                "Live-sample daily contract must grant Mutagen DNA, Emeralds, and bonus Dino Medkit");

        t.assertTrue(PaleontologistVillager.PALEONTOLOGIST != null && PaleontologistVillager.PALEONTOLOGIST_POI != null,
                "Paleontologist villager profession and POI must be registered");
        for (int lvl = 1; lvl <= 5; lvl++) {
            var offers = PaleontologistVillager.listingsForLevel(lvl);
            t.assertTrue(!offers.isEmpty(), "Expected trades at Paleontologist level " + lvl);
            for (var listing : offers) {
                t.assertTrue(listing.getOffer(player, world.random) != null, "Trade offer must resolve at level " + lvl);
            }
        }
        for (var listing : PaleontologistVillager.wandererRareListings()) {
            t.assertTrue(listing.getOffer(player, world.random) != null, "Wandering Trader offer must resolve");
        }

        var tableKey = net.minecraft.resources.ResourceKey.create(
                net.minecraft.core.registries.Registries.LOOT_TABLE,
                DinoWorld.id("chests/vanilla_paleo_finds"));
        var lootTable = world.getServer().reloadableRegistries().getLootTable(tableKey);
        t.assertTrue(lootTable != net.minecraft.world.level.storage.loot.LootTable.EMPTY,
                "dinoworld:chests/vanilla_paleo_finds loot table must exist");

        t.succeed();
    }
}
