package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.dinoworldteam.dinoworld.splicer.DnaSplicer;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Container;
import net.minecraft.world.Containers;
import net.minecraft.world.WorldlyContainer;
import net.fabricmc.fabric.api.screenhandler.v1.ExtendedScreenHandlerFactory;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.BlockHitResult;

public final class LabStorage extends BlockEntity implements WorldlyContainer, ExtendedScreenHandlerFactory<LabMenuData> {
    public static final int SLOT_COUNT = 6;
    public static final int MUTAGEN_MAX_BUFFER = 256;
    public static volatile boolean disableRandomFailuresForTest = false;
    public static volatile boolean forceFossilDnaForTest = false;
    private ItemStack sample = ItemStack.EMPTY;
    private ItemStack pendingFossilOut = ItemStack.EMPTY;

    public static ItemStack rollFossilResult(net.minecraft.util.RandomSource random, boolean cold) {
        if (forceFossilDnaForTest || random.nextDouble() < DinoConfig.DNA_YIELD.get()) {
            var pool = DinoRegistry.ENTRIES.stream()
                    .filter(e -> e.species().hybrid() == null && Expansion.ice(e.species()) == cold)
                    .toList();
            if (!pool.isEmpty()) return new ItemStack(pool.get(random.nextInt(pool.size())).dna().get());
        }
        Item[] commons = cold
                ? new Item[]{Items.BONE_MEAL, Items.BONE_MEAL, Items.BONE, Items.SNOWBALL, Items.FLINT, Items.GRAVEL, Items.CLAY_BALL}
                : new Item[]{Items.BONE_MEAL, Items.BONE_MEAL, Items.BONE, Items.FLINT, Items.GRAVEL, Items.CLAY_BALL, Items.COARSE_DIRT};
        Item pick = commons[random.nextInt(commons.length)];
        int count = pick == Items.BONE_MEAL ? 1 + random.nextInt(3) : 1 + random.nextInt(2);
        return new ItemStack(pick, count);
    }
    boolean skipFailureForTest = false;
    private net.minecraft.util.RandomSource failureRandomForTest;

    /** Isolate this lab's failure rolls without reseeding the world or other tests. */
    public void seedFailureRollsForTest(long seed) {
        if (level == null || !(level.getServer() instanceof net.minecraft.gametest.framework.GameTestServer))
            throw new IllegalStateException("Failure seeds are only available in GameTest worlds");
        failureRandomForTest = net.minecraft.util.RandomSource.create(seed);
    }

    private static final int DNA_TICKS = 60;
    private static final int ARCHAEOLOGY_TICKS = 50;
    private static final int HYBRID_TICKS = 100;
    private static final int FOOD_TICKS = 40;

    // Keep package-private slot/progress/operator names intact for GameTests and legacy helpers.
    ItemStack slot = ItemStack.EMPTY;
    private final ItemStack[] extra = {
            ItemStack.EMPTY, ItemStack.EMPTY, ItemStack.EMPTY, ItemStack.EMPTY, ItemStack.EMPTY
    };
    int progress;
    UUID operator;
    private int lastStatus;
    int mutagenStored;
    int pendingMutagenCost;
    int failTicks;

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int index) {
            return switch (index) {
                case 0 -> progress;
                case 1 -> maxProgress();
                case 2 -> temperature();
                case 3 -> statusCode();
                case 4 -> mutagenStored;
                case 5 -> pendingMutagenCost;
                default -> 0;
            };
        }

        @Override
        public void set(int index, int value) {
            if (index == 0) progress = value;
            else if (index == 3) lastStatus = value;
            else if (index == 4) mutagenStored = value;
            else if (index == 5) pendingMutagenCost = value;
        }

        @Override
        public int getCount() {
            return 6;
        }
    };

    public LabStorage(BlockPos pos, BlockState state) {
        super(Expansion.STORAGE.get(), pos, state);
    }

    public String machineId() {
        return BuiltInRegistries.BLOCK.getKey(getBlockState().getBlock()).getPath();
    }

    public ContainerData data() {
        return data;
    }

    // CONFIG is immutable for the lifetime of the registry. Defer until registration finishes.
    private static final class PlantPool {
        static final Set<String> KINDS = Set.of("sapling", "plant", "aquatic_plant");
        static final List<String> IDS = Expansion.CONFIG.blocks().entrySet().stream()
                .filter(e -> KINDS.contains(e.getValue().kind()))
                .map(java.util.Map.Entry::getKey).toList();
    }

    static List<String> plants() {
        return PlantPool.IDS;
    }

    private boolean processing;
    private void inputChanged(int index) {
        if (processing) return;
        boolean hybrid = machineId().equals("hybrid_splicing_chamber");
        if (index != 0 && !(index == 1 && (hybrid || machineId().equals("food_synthesizer")))) return;
        if (index == 0) operator = null;
        if (hybrid) pendingMutagenCost = 0;
        resetProgress(0);
    }

    void recordDeposit(Player player, ItemStack before) {
        if (!(player instanceof ServerPlayer) || slot.isEmpty()) return;
        if (!ItemStack.isSameItemSameComponents(before, slot)) {
            operator = player.getUUID();
            setChanged();
        }
    }

    public int maxProgress() {
        return switch (machineId()) {
            case "dna_analyzer" -> DNA_TICKS;
            case "archaeology_analyzer" -> ARCHAEOLOGY_TICKS;
            case "egg_incubator" -> Math.max(1, DinoConfig.INCUBATION.get());
            case "hybrid_splicing_chamber" -> HYBRID_TICKS;
            case "food_synthesizer" -> FOOD_TICKS;
            default -> 0;
        };
    }

    private long trophyTick = Long.MIN_VALUE;
    private boolean nearbyTrophy;

    private boolean boosted() {
        if (level == null) return false;
        long now = level.getGameTime();
        if (trophyTick == Long.MIN_VALUE || now < trophyTick || now - trophyTick >= 20) {
            trophyTick = now;
            nearbyTrophy = ExplorationSites.hasTrophyAura(level, getBlockPos());
        }
        return nearbyTrophy;
    }

    int temperature() {
        if (level == null) return 30;
        int ambient = level.getBiome(getBlockPos()).value().coldEnoughToSnow(getBlockPos()) ? 24 : 30;
        if (level.getBlockState(getBlockPos().below()).is(Blocks.MAGMA_BLOCK)) ambient += 5;
        if (machineId().equals("egg_incubator")) {
            if (isHeater(getItem(1))) ambient += 6;
            if (boosted()) ambient += 6;
        }
        return ambient;
    }

    public int statusCode() {
        if (!machineId().equals("time_machine")) return failTicks > 0 ? 5 : lastStatus;
        if (level == null) return 0;
        Direction facing = getBlockState().hasProperty(BlockStateProperties.HORIZONTAL_FACING)
                ? getBlockState().getValue(BlockStateProperties.HORIZONTAL_FACING)
                : Direction.NORTH;
        if (TimeTravel.hasSidePortal(level, getBlockPos(), facing)) {
            return 4;
        }
        if (slot.isEmpty()) return 0;
        if (!TimeTravel.canPlaceSidePortal(level, getBlockPos(), facing)) return 3;
        if (slot.is(Expansion.item("mesozoic_portal_key"))) return 1;
        if (slot.is(Expansion.item("ice_age_portal_key"))) return 2;
        return 0;
    }

    public static boolean isColdSample(ItemStack stack) {
        return stack.is(Expansion.item("frozen_meat"))
                || stack.is(Expansion.item("ice_age_fossil"));
    }

    public static boolean isWarmSample(ItemStack stack) {
        return stack.is(Expansion.item("mesozoic_fossil"));
    }

    public static boolean isNaturalDna(ItemStack stack) {
        if (stack.isEmpty()) return false;
        for (var e : DinoRegistry.ENTRIES) {
            if (e.species().hybrid() == null && stack.is(e.dna().get())) return true;
        }
        return false;
    }

    public static boolean isAnyDna(ItemStack stack) {
        if (stack.isEmpty()) return false;
        for (var e : DinoRegistry.ENTRIES) {
            if (stack.is(e.dna().get())) return true;
        }
        return false;
    }

    public static boolean isHeater(ItemStack stack) {
        return stack.is(Items.MAGMA_BLOCK) || stack.is(Items.BLAZE_POWDER)
                || stack.is(Items.COAL) || stack.is(Items.CHARCOAL);
    }

    public static boolean isRawFood(ItemStack stack) {
        String kind = FoodRules.kind(stack);
        return !kind.isEmpty() && !stack.is(Expansion.item(kind + "_ration"));
    }

    public static boolean isPortalKey(ItemStack stack) {
        return stack.is(Expansion.item("mesozoic_portal_key"))
                || stack.is(Expansion.item("ice_age_portal_key"));
    }

    private ServerPlayer onlineOperator(ServerLevel world) {
        return operator == null ? null : world.getServer().getPlayerList().getPlayer(operator);
    }

    private boolean canAcceptOutput(int outSlot, ItemStack stack) {
        if (stack.isEmpty()) return false;
        ItemStack cur = getItem(outSlot);
        if (cur.isEmpty()) return true;
        return ItemStack.isSameItemSameComponents(cur, stack)
                && cur.getCount() + stack.getCount() <= Math.min(cur.getMaxStackSize(), getMaxStackSize());
    }

    private void insertOutput(int outSlot, ItemStack stack) {
        if (stack.isEmpty()) return;
        ItemStack cur = getItem(outSlot);
        if (cur.isEmpty()) {
            setItem(outSlot, stack.copy());
        } else if (ItemStack.isSameItemSameComponents(cur, stack)) {
            cur.grow(stack.getCount());
            setChanged();
        }
    }

    public boolean hasFoodFor(Species species) {
        for (int i = 0; i < SLOT_COUNT; i++) {
            ItemStack st = getItem(i);
            if (!st.isEmpty() && FoodRules.nutrition(species, st) > 0) return true;
        }
        return false;
    }

    public int consumeFoodFor(Species species) {
        for (int i = 0; i < SLOT_COUNT; i++) {
            ItemStack st = getItem(i);
            int nutrition = st.isEmpty() ? 0 : FoodRules.nutrition(species, st);
            if (nutrition > 0) {
                st.shrink(1);
                if (st.isEmpty()) setItem(i, ItemStack.EMPTY);
                else setChanged();
                return nutrition;
            }
        }
        return 0;
    }

    public boolean ignitePortal(ServerLevel world) {
        if (!machineId().equals("time_machine") || !isPortalKey(slot)) return false;
        boolean ice = slot.is(Expansion.item("ice_age_portal_key"));
        Direction facing = getBlockState().hasProperty(BlockStateProperties.HORIZONTAL_FACING)
                ? getBlockState().getValue(BlockStateProperties.HORIZONTAL_FACING)
                : Direction.NORTH;
        if (!TimeTravel.canPlaceSidePortal(world, getBlockPos(), facing)) return false;
        TimeTravel.placePortalSide(world, getBlockPos(), ice, facing);
        setChanged();
        return true;
    }

    private boolean rollFailure(ServerLevel world, double chance) {
        var random = failureRandomForTest == null ? world.random : failureRandomForTest;
        if (skipFailureForTest || disableRandomFailuresForTest || random.nextDouble() >= chance) return false;
        failTicks = 80;
        lastStatus = 5;
        world.playSound(null, getBlockPos(), SoundEvents.FIRE_EXTINGUISH, SoundSource.BLOCKS, 0.7f, 0.85f);
        world.sendParticles(ParticleTypes.SMOKE, getBlockPos().getX() + 0.5, getBlockPos().getY() + 1.05, getBlockPos().getZ() + 0.5, 12, 0.25, 0.25, 0.25, 0.03);
        var sp = onlineOperator(world);
        if (sp != null) sp.displayClientMessage(Component.translatable("msg.dinoworld.machine_failed"), true);
        setChanged();
        return true;
    }

    public static boolean rollQuickFailure(ServerLevel world, BlockPos pos, ServerPlayer player, double chance) {
        if (disableRandomFailuresForTest || world.random.nextDouble() >= chance) return false;
        world.playSound(null, pos, SoundEvents.FIRE_EXTINGUISH, SoundSource.BLOCKS, 0.7f, 0.85f);
        world.sendParticles(ParticleTypes.SMOKE, pos.getX() + 0.5, pos.getY() + 1.05, pos.getZ() + 0.5, 12, 0.25, 0.25, 0.25, 0.03);
        if (player != null) player.displayClientMessage(Component.translatable("msg.dinoworld.machine_failed"), true);
        return true;
    }

    public void dropMutagen(net.minecraft.world.level.Level world, BlockPos pos) {
        int remaining = mutagenStored;
        mutagenStored = 0;
        Item mutagen = Expansion.item("mutagen_dna");
        while (remaining > 0) {
            int drop = Math.min(64, remaining);
            Containers.dropItemStack(world, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, new ItemStack(mutagen, drop));
            remaining -= drop;
        }
    }

    public void tick(ServerLevel world) {
        // Keep credit through consumption, until the award or failure has been delivered.
        processing = true;
        try {
            process(world);
        } finally {
            processing = false;
            if (slot.isEmpty()) operator = null;
        }
    }

    private void process(ServerLevel world) {
        if (failTicks > 0) {
            failTicks--;
            if (failTicks == 0) setChanged();
        }
        switch (machineId()) {
            case "dna_analyzer" -> tickDnaAnalyzer(world);
            case "archaeology_analyzer" -> tickArchaeologyAnalyzer(world);
            case "egg_incubator" -> tickIncubator(world);
            case "hybrid_splicing_chamber" -> tickHybridChamber(world);
            case "food_synthesizer" -> tickFoodSynthesizer(world);
            default -> {
                if (progress != 0) {
                    progress = 0;
                    setChanged();
                }
            }
        }
    }

    private void tickDnaAnalyzer(ServerLevel world) {
        ItemStack in0 = getItem(0);
        ItemStack in1 = getItem(1);
        if (in0.isEmpty()) {
            resetProgress(0);
            return;
        }
        if (!ItemStack.isSameItemSameComponents(sample, in0)) {
            if (!sample.isEmpty()) resetProgress(0);
            sample = in0.copyWithCount(1);
            setChanged();
        }
        // Mode A: Natural DNA (Slot 0) + Chicken Egg (Slot 1) -> Embryo (Slot 2)
        if (!in1.isEmpty() && in1.is(Items.EGG)) {
            DinoRegistry.Entry matched = null;
            for (var e : DinoRegistry.ENTRIES) {
                if (e.species().hybrid() == null && in0.is(e.dna().get())) {
                    matched = e;
                    break;
                }
            }
            if (matched != null) {
                ItemStack embryoOut = new ItemStack(matched.embryo().get());
                if (!canAcceptOutput(2, embryoOut)) {
                    resetProgress(3);
                    return;
                }
                lastStatus = 1;
                progress++;
                setChanged();
                if (progress >= DNA_TICKS) {
                    removeItem(0, 1);
                    removeItem(1, 1);
                    progress = 0;
                    if (rollFailure(world, DinoConfig.DNA.get())) return;
                    insertOutput(2, embryoOut);
                    var sp = onlineOperator(world);
                    if (sp != null) Expansion.award(sp, "analyze_dna");
                    setChanged();
                }
                return;
            }
        }
        // Mode B: Fossil / Bone / Frozen Meat (Slot 0) -> Random Era DNA (Slot 2)
        boolean cold = isColdSample(in0);
        boolean warm = isWarmSample(in0);
        if (cold || warm) {
            if (progress < DNA_TICKS - 1) {
                lastStatus = 1;
                progress++;
                setChanged();
                return;
            }
            if (pendingFossilOut.isEmpty()) {
                pendingFossilOut = rollFossilResult(world.random, cold);
                setChanged();
            }
            if (!canAcceptOutput(2, pendingFossilOut)) {
                lastStatus = 3;
                return;
            }
            ItemStack result = pendingFossilOut;
            pendingFossilOut = ItemStack.EMPTY;
            removeItem(0, 1);
            progress = 0;
            if (rollFailure(world, DinoConfig.DNA.get())) return;
            insertOutput(2, result);
            if (LabStorage.isNaturalDna(result)) {
                var sp = onlineOperator(world);
                if (sp != null) Expansion.award(sp, "analyze_dna");
            }
            setChanged();
            return;
        }
        resetProgress(0);
    }

    private void tickArchaeologyAnalyzer(ServerLevel world) {
        ItemStack in0 = getItem(0);
        if (in0.isEmpty()) {
            resetProgress(0);
            return;
        }
        if (in0.is(Expansion.item("prehistoric_plant_fossil"))) {
            if (!getItem(1).isEmpty()) {
                resetProgress(3);
                return;
            }
            var plants = LabStorage.plants();
            if (plants.isEmpty()) {
                resetProgress(0);
                return;
            }
            lastStatus = 1;
            progress++;
            setChanged();
            if (progress >= ARCHAEOLOGY_TICKS) {
                var chosen = plants.get(world.random.nextInt(plants.size()));
                removeItem(0, 1);
                progress = 0;
                if (rollFailure(world, DinoConfig.ARCH.get())) return;
                insertOutput(1, new ItemStack(Expansion.item(chosen)));
                setChanged();
            }
            return;
        }
        if (in0.is(Expansion.item("ancient_inscribed_stone"))) {
            ItemStack fragSample = new ItemStack(Expansion.item("ancient_map_fragment"));
            ItemStack mealSample = new ItemStack(Items.BONE_MEAL);
            if (!canAcceptOutput(1, fragSample) || !canAcceptOutput(2, mealSample)) {
                resetProgress(3);
                return;
            }
            lastStatus = 1;
            progress++;
            setChanged();
            if (progress >= ARCHAEOLOGY_TICKS) {
                removeItem(0, 1);
                progress = 0;
                if (rollFailure(world, DinoConfig.ARCH.get())) return;
                var sp = onlineOperator(world);
                if (sp != null) {
                    var pData = com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(sp);
                    var saved = pData.getCompound(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG);
                    var missing = DinoRegistry.ENTRIES.stream()
                            .filter(e -> !saved.getBoolean("dw_lore_" + e.species().id()))
                            .toList();
                    if (!missing.isEmpty()) {
                        var unlocked = missing.get(world.random.nextInt(missing.size()));
                        saved.putBoolean("dw_lore_" + unlocked.species().id(), true);
                        pData.put(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG, saved);
                        sp.displayClientMessage(Component.translatable("msg.dinoworld.discovered",
                                Component.translatable(unlocked.type().get().getDescriptionId())), false);
                    }
                    Expansion.award(sp, "decode");
                }
                if (world.random.nextDouble() < Expansion.CONFIG.fragmentChance()) {
                    insertOutput(1, fragSample);
                }
                insertOutput(2, mealSample);
                progress = 0;
                setChanged();
            }
            return;
        }
        resetProgress(0);
    }

    private void tickIncubator(ServerLevel world) {
        if (slot.isEmpty() || !(getBlockState().getBlock() instanceof LabBlock lab)) {
            resetProgress(0);
            return;
        }
        if (world.getGameTime() % 20 == 0 && operator != null) {
            var viewer = world.getServer().getPlayerList().getPlayer(operator);
            if (viewer != null && viewer.level() == world && getBlockPos().closerToCenterThan(viewer.position(), 7)
                    && viewer.pick(7, 0, false) instanceof BlockHitResult hit && hit.getBlockPos().equals(getBlockPos())) {
                lab.status(viewer, this);
            }
        }
        int target = DinoConfig.INCUBATION.get();
        if (progress < target) {
            if (temperature() >= 30 || world.getGameTime() % 2 == 0) {
                progress = Math.min(target, progress + (world.getGameTime() % 4 == 0 && boosted() ? 2 : 1));
                setChanged();
            }
            lastStatus = temperature() < 30 ? 2 : 1;
            return;
        }
        lastStatus = 3;
        if (world.getGameTime() % 20 != 0) return;
        for (var e : DinoRegistry.ENTRIES) {
            if (slot.is(e.embryo().get()) || slot.is(e.naturalEgg().get())) {
                var pos = getBlockPos().above();
                if (!world.noCollision(e.type().get().getDimensions().scale(.5f).makeBoundingBox(pos.getX() + .5, pos.getY(), pos.getZ() + .5))) {
                    lastStatus = 3;
                    return;
                }
                double failChance = (temperature() < 30 ? DinoConfig.COLD.get() : DinoConfig.WARM.get())
                        * (boosted() ? 0.5 : 1.0);
                if (rollFailure(world, failChance)) {
                    removeItem(0, 1);
                    progress = 0;
                    operator = null;
                    setChanged();
                    return;
                }
                ItemStack hatchedEgg = slot.copyWithCount(1);
                Dinosaur baby = e.type().get().spawn(world, Dinosaur::hatch, pos, MobSpawnType.BREEDING, false, false);
                if (baby != null) {
                    WildVariantsAndScanner.applyHatchedGenetics(baby, hatchedEgg, world.random);
                    var sp = onlineOperator(world);
                    if (sp != null) Expansion.award(sp, "hatch");
                    removeItem(0, 1);
                    progress = 0;
                    lastStatus = 0;
                    operator = null;
                    setChanged();
                }
                return;
            }
        }
    }

    private void tickHybridChamber(ServerLevel world) {
        ItemStack cat = getItem(2);
        if (!cat.isEmpty() && cat.is(Expansion.item("mutagen_dna")) && mutagenStored < MUTAGEN_MAX_BUFFER) {
            int take = Math.min(cat.getCount(), MUTAGEN_MAX_BUFFER - mutagenStored);
            removeItem(2, take);
            mutagenStored += take;
            setChanged();
        }
        ItemStack in0 = getItem(0);
        ItemStack in1 = getItem(1);
        if (in0.isEmpty() || in1.isEmpty()) {
            pendingMutagenCost = 0;
            resetProgress(0);
            return;
        }
        Item product = DnaSplicer.lookup(in0.getItem(), in1.getItem());
        if (product == null) {
            pendingMutagenCost = 0;
            resetProgress(2);
            return;
        }
        if (pendingMutagenCost < DnaSplicer.MUTAGEN_MIN || pendingMutagenCost > DnaSplicer.MUTAGEN_MAX) {
            pendingMutagenCost = DnaSplicer.rollMutagenCost(world.random);
            setChanged();
        }
        if (mutagenStored < pendingMutagenCost) {
            resetProgress(3);
            return;
        }
        ItemStack out = new ItemStack(product);
        if (!canAcceptOutput(3, out)) {
            resetProgress(4);
            return;
        }
        lastStatus = 1;
        progress++;
        setChanged();
        if (progress >= HYBRID_TICKS) {
            removeItem(0, 1);
            removeItem(1, 1);
            mutagenStored = Math.max(0, mutagenStored - pendingMutagenCost);
            pendingMutagenCost = 0;
            progress = 0;
            if (rollFailure(world, DinoConfig.HYBRID.get())) return;
            insertOutput(3, out);
            var sp = onlineOperator(world);
            if (sp != null) {
                Expansion.award(sp, "splice");
                String outId = BuiltInRegistries.ITEM.getKey(product).getPath();
                if (outId.equals("indoraptor_embryo") || outId.equals("monostegotops_embryo")) {
                    Expansion.award(sp, "superhybrid");
                }
            }
            setChanged();
        }
    }

    private void tickFoodSynthesizer(ServerLevel world) {
        ItemStack in0 = getItem(0);
        ItemStack in1 = getItem(1);
        String k0 = isRawFood(in0) ? FoodRules.kind(in0) : "";
        String k1 = isRawFood(in1) ? FoodRules.kind(in1) : "";

        String chosenKind = "";
        int mode = 0; // 1=both(0+1), 2=two from 0, 3=two from 1
        if (!k0.isEmpty() && k0.equals(k1)) {
            chosenKind = k0;
            mode = 1;
        } else if (!k0.isEmpty() && in0.getCount() >= 2) {
            chosenKind = k0;
            mode = 2;
        } else if (!k1.isEmpty() && in1.getCount() >= 2) {
            chosenKind = k1;
            mode = 3;
        }
        if (chosenKind.isEmpty()) {
            resetProgress(0);
            return;
        }
        ItemStack out = new ItemStack(Expansion.item(chosenKind + "_ration"));
        if (!canAcceptOutput(2, out)) {
            resetProgress(3);
            return;
        }
        lastStatus = 1;
        progress++;
        setChanged();
        if (progress >= FOOD_TICKS) {
            if (mode == 1) {
                removeItem(0, 1);
                removeItem(1, 1);
            } else if (mode == 2) {
                removeItem(0, 2);
            } else {
                removeItem(1, 2);
            }
            progress = 0;
            if (rollFailure(world, DinoConfig.FOOD.get())) return;
            insertOutput(2, out);
            setChanged();
        }
    }

    private void resetProgress(int status) {
        pendingFossilOut = ItemStack.EMPTY;
        boolean dirty = progress != 0;
        progress = 0;
        lastStatus = failTicks > 0 ? 5 : status;
        if (dirty) setChanged();
    }

    // --- WorldlyContainer (Hopper & Modded Pipe Automation) ---
    private static final int[] ALL_SLOTS = {0, 1, 2, 3, 4, 5};
    private static final int[] SLOT_0 = {0};
    private static final int[] SLOT_1 = {1};
    private static final int[] SLOT_2 = {2};
    private static final int[] SLOT_3 = {3};
    private static final int[] SLOTS_0_1 = {0, 1};
    private static final int[] SLOTS_1_2 = {1, 2};
    private static final int[] NO_SLOTS = {};

    @Override
    public int[] getSlotsForFace(Direction side) {
        return switch (machineId()) {
            case "feeder" -> side == Direction.DOWN ? NO_SLOTS : ALL_SLOTS;
            case "dna_analyzer" -> side == Direction.DOWN ? SLOT_2 : (side == Direction.UP ? SLOT_0 : SLOT_1);
            case "archaeology_analyzer" -> side == Direction.DOWN ? SLOTS_1_2 : SLOT_0;
            case "egg_incubator" -> side == Direction.DOWN ? NO_SLOTS : (side == Direction.UP ? SLOT_0 : SLOT_1);
            case "food_synthesizer" -> side == Direction.DOWN ? SLOT_2 : SLOTS_0_1;
            case "hybrid_splicing_chamber" -> side == Direction.DOWN ? SLOT_3 : (side == Direction.UP ? SLOTS_0_1 : SLOT_2);
            default -> NO_SLOTS;
        };
    }

    @Override
    public boolean canPlaceItem(int index, ItemStack stack) {
        if (index == 0 && machineId().equals("egg_incubator")) {
            return slot.isEmpty() && isIncubatable(stack);
        }
        return true;
    }

    @Override
    public boolean canPlaceItemThroughFace(int index, ItemStack stack, Direction side) {
        if (stack.isEmpty() || side == Direction.DOWN) return false;
        return switch (machineId()) {
            case "feeder" -> !FoodRules.kind(stack).isEmpty();
            case "dna_analyzer" -> index == 0
                    ? (isWarmSample(stack) || isColdSample(stack) || isNaturalDna(stack))
                    : (index == 1 && stack.is(Items.EGG));
            case "archaeology_analyzer" -> index == 0
                    && (stack.is(Expansion.item("prehistoric_plant_fossil")) || stack.is(Expansion.item("ancient_inscribed_stone")));
            case "egg_incubator" -> index == 0
                    ? slot.isEmpty() && isIncubatable(stack)
                    : (index == 1 && isHeater(stack));
            case "food_synthesizer" -> (index == 0 || index == 1) && isRawFood(stack);
            case "hybrid_splicing_chamber" -> index == 2
                    ? stack.is(Expansion.item("mutagen_dna"))
                    : ((index == 0 || index == 1) && isAnyDna(stack));
            default -> false;
        };
    }

    @Override
    public boolean canTakeItemThroughFace(int index, ItemStack stack, Direction side) {
        if (side != Direction.DOWN) return false;
        return switch (machineId()) {
            case "dna_analyzer", "food_synthesizer" -> index == 2;
            case "archaeology_analyzer" -> index == 1 || index == 2;
            case "hybrid_splicing_chamber" -> index == 3;
            default -> false;
        };
    }

    private static boolean isIncubatable(ItemStack stack) {
        if (stack.isEmpty()) return false;
        for (var e : DinoRegistry.ENTRIES) {
            if (stack.is(e.embryo().get()) || stack.is(e.naturalEgg().get())) return true;
        }
        return false;
    }

    // --- Container implementation ---
    @Override
    public int getContainerSize() {
        return SLOT_COUNT;
    }

    @Override
    public boolean isEmpty() {
        for (int i = 0; i < SLOT_COUNT; i++) {
            if (!getItem(i).isEmpty()) return false;
        }
        return true;
    }

    @Override
    public ItemStack getItem(int index) {
        if (index == 0) return slot;
        if (index >= 1 && index < SLOT_COUNT) return extra[index - 1];
        return ItemStack.EMPTY;
    }

    @Override
    public ItemStack removeItem(int index, int count) {
        ItemStack current = getItem(index);
        if (current.isEmpty() || count <= 0) return ItemStack.EMPTY;
        ItemStack split = current.split(count);
        if (current.isEmpty()) {
            inputChanged(index);
            if (index == 0) slot = ItemStack.EMPTY;
            else if (index >= 1 && index < SLOT_COUNT) extra[index - 1] = ItemStack.EMPTY;
        }
        setChanged();
        return split;
    }

    @Override
    public ItemStack removeItemNoUpdate(int index) {
        ItemStack current = getItem(index);
        if (current.isEmpty()) return ItemStack.EMPTY;
        inputChanged(index);
        if (index == 0) slot = ItemStack.EMPTY;
        else if (index >= 1 && index < SLOT_COUNT) extra[index - 1] = ItemStack.EMPTY;
        return current;
    }

    @Override
    public void setItem(int index, ItemStack stack) {
        ItemStack bounded = stack == null ? ItemStack.EMPTY : stack;
        if (bounded.isEmpty() || !ItemStack.isSameItemSameComponents(getItem(index), bounded)) {
            inputChanged(index);
        }
        if (bounded.getCount() > getMaxStackSize()) {
            bounded.setCount(getMaxStackSize());
        }
        if (index == 0) {
            var previous = slot;
            slot = bounded;
            if (level instanceof ServerLevel world && !bounded.isEmpty() && previous.getItem()!=bounded.getItem()
                    && machineId().equals("time_machine") && bounded.is(Expansion.item("ice_age_portal_key"))) {
                TimeTravel.prepareIceKey(world);
            }
        }
        else if (index >= 1 && index < SLOT_COUNT) extra[index - 1] = bounded;
        setChanged();
    }

    @Override
    public boolean stillValid(Player player) {
        return Container.stillValidBlockEntity(this, player);
    }

    @Override
    public void clearContent() {
        inputChanged(0);
        slot = ItemStack.EMPTY;
        for (int i = 0; i < extra.length; i++) extra[i] = ItemStack.EMPTY;
        setChanged();
    }

    @Override
    public LabMenuData getScreenOpeningData(ServerPlayer player) {
        return new LabMenuData(this.worldPosition, machineId());
    }

    // --- MenuProvider implementation ---
    @Override
    public Component getDisplayName() {
        return Component.translatable("block.dinoworld." + machineId());
    }

    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inv, Player player) {
        return new LabMenu(id, inv, this, machineId(), data);
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider regs) {
        super.saveAdditional(tag, regs);
        if (!slot.isEmpty()) tag.put("Slot", slot.save(regs));
        CompoundTag extraTag = new CompoundTag();
        for (int i = 0; i < extra.length; i++) {
            if (!extra[i].isEmpty()) {
                extraTag.put(Integer.toString(i + 1), extra[i].save(regs));
            }
        }
        if (!extraTag.isEmpty()) tag.put("Extra", extraTag);
        if (!sample.isEmpty()) tag.put("AnalyzerSample", sample.save(regs));
        if (!pendingFossilOut.isEmpty()) tag.put("AnalyzerPending", pendingFossilOut.save(regs));
        tag.putInt("Progress", progress);
        tag.putInt("MutagenStored", mutagenStored);
        tag.putInt("PendingMutagenCost", pendingMutagenCost);
        tag.putInt("FailTicks", failTicks);
        if (operator != null) tag.putUUID("Operator", operator);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider regs) {
        super.loadAdditional(tag, regs);
        slot = ItemStack.parseOptional(regs, tag.getCompound("Slot"));
        CompoundTag extraTag = tag.getCompound("Extra");
        for (int i = 0; i < extra.length; i++) {
            String key = Integer.toString(i + 1);
            extra[i] = extraTag.contains(key) ? ItemStack.parseOptional(regs, extraTag.getCompound(key)) : ItemStack.EMPTY;
        }
        sample = ItemStack.parseOptional(regs, tag.getCompound("AnalyzerSample"));
        pendingFossilOut = ItemStack.parseOptional(regs, tag.getCompound("AnalyzerPending"));
        progress = tag.getInt("Progress");
        mutagenStored = Math.clamp(tag.getInt("MutagenStored"), 0, MUTAGEN_MAX_BUFFER);
        pendingMutagenCost = tag.getInt("PendingMutagenCost");
        failTicks = tag.getInt("FailTicks");
        operator = tag.hasUUID("Operator") ? tag.getUUID("Operator") : null;
    }
}
