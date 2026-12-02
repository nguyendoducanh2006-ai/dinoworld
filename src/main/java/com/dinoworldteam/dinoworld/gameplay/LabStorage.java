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
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Container;
import net.minecraft.world.MenuProvider;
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

public final class LabStorage extends BlockEntity implements Container, MenuProvider {
    public static final int SLOT_COUNT = 6;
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

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int index) {
            return switch (index) {
                case 0 -> progress;
                case 1 -> maxProgress();
                case 2 -> temperature();
                case 3 -> statusCode();
                default -> 0;
            };
        }

        @Override
        public void set(int index, int value) {
            if (index == 0) progress = value;
            else if (index == 3) lastStatus = value;
        }

        @Override
        public int getCount() {
            return 4;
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

    public void setOperator(ServerPlayer player) {
        operator = player.getUUID();
        setChanged();
    }

    public int maxProgress() {
        return switch (machineId()) {
            case "dna_analyzer" -> DNA_TICKS;
            case "archaeology_analyzer" -> ARCHAEOLOGY_TICKS;
            case "egg_incubator" -> Math.max(1, Expansion.CONFIG.incubationTicks());
            case "hybrid_splicing_chamber" -> HYBRID_TICKS;
            case "food_synthesizer" -> FOOD_TICKS;
            default -> 0;
        };
    }

    int temperature() {
        if (level == null) return 30;
        int ambient = level.getBiome(getBlockPos()).value().coldEnoughToSnow(getBlockPos()) ? 24 : 29;
        if (level.getBlockState(getBlockPos().below()).is(Blocks.MAGMA_BLOCK)) ambient += 5;
        if (machineId().equals("egg_incubator") && isHeater(getItem(1))) ambient += 6;
        return ambient + Math.min(9, progress / 80);
    }

    public int statusCode() {
        if (!machineId().equals("time_machine")) return lastStatus;
        if (level == null) return 0;
        var up1 = getBlockPos().above();
        var up2 = up1.above();
        var s1 = level.getBlockState(up1);
        if (s1.is(BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("mesozoic_gate")))
                || s1.is(BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id("ice_age_gate")))) {
            return 4;
        }
        if (slot.isEmpty()) return 0;
        if (!level.isEmptyBlock(up1) || !level.isEmptyBlock(up2)) return 3;
        if (slot.is(Expansion.item("mesozoic_portal_key"))) return 1;
        if (slot.is(Expansion.item("ice_age_portal_key"))) return 2;
        return 0;
    }

    public static boolean isColdSample(ItemStack stack) {
        return stack.is(Expansion.item("frozen_meat"))
                || stack.is(Expansion.item("ice_age_bone"))
                || stack.is(Expansion.item("ice_age_fossil"));
    }

    public static boolean isWarmSample(ItemStack stack) {
        return stack.is(Expansion.item("mesozoic_fossil"))
                || stack.is(Expansion.item("dinosaur_bone"));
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
        var base = getBlockPos().above();
        if (!world.isEmptyBlock(base) || !world.isEmptyBlock(base.above())) return false;
        Direction facing = getBlockState().hasProperty(BlockStateProperties.HORIZONTAL_FACING)
                ? getBlockState().getValue(BlockStateProperties.HORIZONTAL_FACING)
                : Direction.NORTH;
        TimeTravel.placePortal(world, base, ice, facing);
        setChanged();
        return true;
    }

    public void tick(ServerLevel world) {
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
                    insertOutput(2, embryoOut);
                    progress = 0;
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
            if (!getItem(2).isEmpty()) {
                resetProgress(3);
                return;
            }
            var pool = DinoRegistry.ENTRIES.stream()
                    .filter(e -> e.species().hybrid() == null && Expansion.ice(e.species()) == cold)
                    .toList();
            if (pool.isEmpty()) {
                resetProgress(0);
                return;
            }
            lastStatus = 1;
            progress++;
            setChanged();
            if (progress >= DNA_TICKS) {
                var picked = pool.get(world.random.nextInt(pool.size()));
                removeItem(0, 1);
                insertOutput(2, new ItemStack(picked.dna().get()));
                progress = 0;
                var sp = onlineOperator(world);
                if (sp != null) Expansion.award(sp, "analyze_dna");
                setChanged();
            }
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
            var plants = Expansion.CONFIG.blocks().entrySet().stream()
                    .filter(e -> Set.of("sapling", "plant", "aquatic_plant").contains(e.getValue().kind()))
                    .toList();
            if (plants.isEmpty()) {
                resetProgress(0);
                return;
            }
            lastStatus = 1;
            progress++;
            setChanged();
            if (progress >= ARCHAEOLOGY_TICKS) {
                var chosen = plants.get(world.random.nextInt(plants.size())).getKey();
                removeItem(0, 1);
                insertOutput(1, new ItemStack(Expansion.item(chosen)));
                progress = 0;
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
                var sp = onlineOperator(world);
                if (sp != null) {
                    var pData = sp.getPersistentData();
                    var saved = pData.getCompound(Player.PERSISTED_NBT_TAG);
                    var missing = DinoRegistry.ENTRIES.stream()
                            .filter(e -> !saved.getBoolean("dw_lore_" + e.species().id()))
                            .toList();
                    if (!missing.isEmpty()) {
                        var unlocked = missing.get(world.random.nextInt(missing.size()));
                        saved.putBoolean("dw_lore_" + unlocked.species().id(), true);
                        pData.put(Player.PERSISTED_NBT_TAG, saved);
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
        int target = Expansion.CONFIG.incubationTicks();
        if (progress < target) {
            if (temperature() >= 30 || world.getGameTime() % 2 == 0) {
                progress++;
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
                if (e.type().get().spawn(world, Dinosaur::hatch, pos, MobSpawnType.BREEDING, false, false) != null) {
                    var sp = onlineOperator(world);
                    if (sp != null) Expansion.award(sp, "hatch");
                    slot = ItemStack.EMPTY;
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
        ItemStack in0 = getItem(0);
        ItemStack in1 = getItem(1);
        if (in0.isEmpty() || in1.isEmpty()) {
            resetProgress(0);
            return;
        }
        Item product = DnaSplicer.lookup(in0.getItem(), in1.getItem());
        if (product == null) {
            resetProgress(2);
            return;
        }
        if (!getItem(2).is(Items.AMETHYST_SHARD)) {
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
            removeItem(2, 1);
            insertOutput(3, out);
            progress = 0;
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
            insertOutput(2, out);
            progress = 0;
            setChanged();
        }
    }

    private void resetProgress(int status) {
        boolean dirty = progress != 0;
        progress = 0;
        lastStatus = status;
        if (dirty) setChanged();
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
        if (index == 0) slot = ItemStack.EMPTY;
        else if (index >= 1 && index < SLOT_COUNT) extra[index - 1] = ItemStack.EMPTY;
        return current;
    }

    @Override
    public void setItem(int index, ItemStack stack) {
        ItemStack bounded = stack == null ? ItemStack.EMPTY : stack;
        if (bounded.getCount() > getMaxStackSize()) {
            bounded.setCount(getMaxStackSize());
        }
        if (index == 0) slot = bounded;
        else if (index >= 1 && index < SLOT_COUNT) extra[index - 1] = bounded;
        setChanged();
    }

    @Override
    public boolean stillValid(Player player) {
        return Container.stillValidBlockEntity(this, player);
    }

    @Override
    public void clearContent() {
        slot = ItemStack.EMPTY;
        for (int i = 0; i < extra.length; i++) extra[i] = ItemStack.EMPTY;
        setChanged();
    }

    // --- MenuProvider implementation ---
    @Override
    public Component getDisplayName() {
        return Component.translatable("block.dinoworld." + machineId());
    }

    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inv, Player player) {
        if (player instanceof ServerPlayer sp) {
            operator = sp.getUUID();
        }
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
        tag.putInt("Progress", progress);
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
        progress = tag.getInt("Progress");
        operator = tag.hasUUID("Operator") ? tag.getUUID("Operator") : null;
    }
}
