package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.registry.*;
import net.minecraft.core.*;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.*;

public final class LabBlock extends Block implements EntityBlock {
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;
    private static final VoxelShape COMPACT_SHAPE = Block.box(1, 0, 1, 15, 16, 15);
    private static final VoxelShape TABLE_SHAPE = Block.box(0, 0, 0, 16, 15, 16);
    final String name;

    LabBlock(String name, Properties p) {
        super(p);
        this.name = name;
        registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
        return defaultBlockState().setValue(FACING, ctx.getHorizontalDirection().getOpposite());
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rot) {
        return state.setValue(FACING, rot.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return state.rotate(mirror.getRotation(state.getValue(FACING)));
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return (name.equals("feeder") || name.equals("archaeology_analyzer")) ? TABLE_SHAPE : COMPACT_SHAPE;
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new LabStorage(pos, state);
    }

    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level world, BlockState state, BlockEntityType<T> t) {
        return !world.isClientSide && !name.equals("feeder")
                ? (l, p, s, be) -> ((LabStorage) be).tick((ServerLevel) l)
                : null;
    }

    @Override
    protected void onRemove(BlockState old, Level level, BlockPos pos, BlockState next, boolean moved) {
        if (old.getBlock() != next.getBlock() && level.getBlockEntity(pos) instanceof LabStorage lab) {
            Containers.dropContents(level, pos, lab);
        }
        super.onRemove(old, level, pos, next, moved);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState s, Level level, BlockPos pos, Player p, BlockHitResult hit) {
        if (!level.isClientSide && level.getBlockEntity(pos) instanceof LabStorage lab && p instanceof ServerPlayer sp) {
            if (p.isShiftKeyDown() && !lab.slot.isEmpty() && (name.equals("egg_incubator") || name.equals("feeder"))) {
                give(p, lab.slot);
                lab.slot = ItemStack.EMPTY;
                lab.progress = 0;
                lab.setChanged();
            } else {
                lab.setOperator(sp);
                sp.openMenu(lab, buf -> {
                    buf.writeBlockPos(pos);
                    buf.writeUtf(lab.machineId());
                });
            }
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    static void give(Player p, ItemStack result) {
        if (!p.addItem(result)) p.drop(result, false);
    }

    void status(Player p, LabStorage lab) {
        var label = lab.slot.isEmpty() ? Component.translatable("msg.dinoworld.empty") : lab.slot.getHoverName();
        if (!name.equals("egg_incubator")) {
            if (name.equals("feeder")) {
                p.displayClientMessage(Component.translatable("msg.dinoworld.feeder", label, lab.slot.getCount()), true);
            }
            return;
        }
        int filled = Math.min(10, lab.progress * 10 / Math.max(1, Expansion.CONFIG.incubationTicks()));
        p.displayClientMessage(Component.translatable("msg.dinoworld.lab", label,
                "■".repeat(filled) + "□".repeat(10 - filled),
                100 * lab.progress / Math.max(1, Expansion.CONFIG.incubationTicks()), lab.temperature()), true);
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack held, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
        if (held.isEmpty()) return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        var all = DinoRegistry.ENTRIES;

        switch (name) {
            case "dna_analyzer" -> {
                boolean cold = LabStorage.isColdSample(held);
                boolean warm = LabStorage.isWarmSample(held);
                if (!cold && !warm) {
                    if (hand == InteractionHand.MAIN_HAND && player.getOffhandItem().is(Items.EGG)) {
                        for (var entry : all) {
                            if (entry.species().hybrid() == null && held.is(entry.dna().get())) {
                                if (player instanceof ServerPlayer p) {
                                    p.getOffhandItem().consume(1, p);
                                    held.consume(1, p);
                                    if (!LabStorage.rollQuickFailure((ServerLevel) level, pos, p, LabStorage.DNA_FAIL_CHANCE)) {
                                        give(p, new ItemStack(entry.embryo().get()));
                                        Expansion.award(p, "analyze_dna");
                                    }
                                }
                                return ItemInteractionResult.sidedSuccess(level.isClientSide);
                            }
                        }
                    }
                    return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
                }
                if (player instanceof ServerPlayer p) {
                    var pool = all.stream().filter(e -> e.species().hybrid() == null && Expansion.ice(e.species()) == cold).toList();
                    held.consume(1, p);
                    if (!LabStorage.rollQuickFailure((ServerLevel) level, pos, p, LabStorage.DNA_FAIL_CHANCE)) {
                        give(p, new ItemStack(pool.get(level.random.nextInt(pool.size())).dna().get()));
                        Expansion.award(p, "analyze_dna");
                    }
                }
                return ItemInteractionResult.sidedSuccess(level.isClientSide);
            }
            case "archaeology_analyzer" -> {
                if (held.is(Expansion.item("prehistoric_plant_fossil"))) {
                    var plants = Expansion.CONFIG.blocks().entrySet().stream()
                            .filter(e -> java.util.Set.of("sapling", "plant", "aquatic_plant").contains(e.getValue().kind()))
                            .toList();
                    if (plants.isEmpty()) return ItemInteractionResult.FAIL;
                    if (player instanceof ServerPlayer p) {
                        held.consume(1, p);
                        if (!LabStorage.rollQuickFailure((ServerLevel) level, pos, p, LabStorage.ARCH_FAIL_CHANCE)) {
                            give(p, new ItemStack(Expansion.item(plants.get(level.random.nextInt(plants.size())).getKey())));
                        }
                    }
                    return ItemInteractionResult.sidedSuccess(level.isClientSide);
                }
                if (!held.is(Expansion.item("ancient_inscribed_stone"))) {
                    return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
                }
                if (player instanceof ServerPlayer p) {
                    held.consume(1, p);
                    if (!LabStorage.rollQuickFailure((ServerLevel) level, pos, p, LabStorage.ARCH_FAIL_CHANCE)) {
                        var data = p.getPersistentData();
                        var saved = data.getCompound(Player.PERSISTED_NBT_TAG);
                        var missing = all.stream().filter(e -> !saved.getBoolean("dw_lore_" + e.species().id())).toList();
                        if (!missing.isEmpty()) {
                            var e = missing.get(level.random.nextInt(missing.size()));
                            saved.putBoolean("dw_lore_" + e.species().id(), true);
                            data.put(Player.PERSISTED_NBT_TAG, saved);
                            p.displayClientMessage(Component.translatable("msg.dinoworld.discovered",
                                    Component.translatable(e.type().get().getDescriptionId())), false);
                        }
                        if (level.random.nextDouble() < Expansion.CONFIG.fragmentChance()) {
                            give(p, new ItemStack(Expansion.item("ancient_map_fragment")));
                        }
                        Expansion.award(p, "decode");
                    }
                }
                return ItemInteractionResult.sidedSuccess(level.isClientSide);
            }
            case "egg_incubator" -> {
                if (!(held.getItem() instanceof IncubationItem)) {
                    return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
                }
                if (player instanceof ServerPlayer p && level.getBlockEntity(pos) instanceof LabStorage lab) {
                    if (!lab.slot.isEmpty()) {
                        return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
                    }
                    lab.slot = held.copyWithCount(1);
                    held.consume(1, p);
                    lab.operator = p.getUUID();
                    lab.progress = 0;
                    lab.setChanged();
                    status(p, lab);
                }
                return ItemInteractionResult.sidedSuccess(level.isClientSide);
            }
            case "food_synthesizer" -> {
                String food = FoodRules.kind(held);
                if (food.isEmpty() || held.is(Expansion.item(food + "_ration")) || held.getCount() < 2) {
                    return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
                }
                if (player instanceof ServerPlayer p) {
                    held.consume(2, p);
                    if (!LabStorage.rollQuickFailure((ServerLevel) level, pos, p, LabStorage.FOOD_FAIL_CHANCE)) {
                        give(p, new ItemStack(Expansion.item(food + "_ration")));
                    }
                }
                return ItemInteractionResult.sidedSuccess(level.isClientSide);
            }
            case "feeder" -> {
                if (FoodRules.kind(held).isEmpty()) {
                    return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
                }
                if (player instanceof ServerPlayer p && level.getBlockEntity(pos) instanceof LabStorage lab) {
                    for (int i = 0; i < LabStorage.SLOT_COUNT; i++) {
                        ItemStack existing = lab.getItem(i);
                        if (existing.isEmpty() || ItemStack.isSameItemSameComponents(held, existing)) {
                            int space = existing.isEmpty() ? held.getMaxStackSize() : existing.getMaxStackSize() - existing.getCount();
                            int amount = Math.min(held.getCount(), space);
                            if (amount > 0) {
                                if (existing.isEmpty()) lab.setItem(i, held.copyWithCount(amount));
                                else {
                                    existing.grow(amount);
                                    lab.setChanged();
                                }
                                held.consume(amount, p);
                                lab.operator = p.getUUID();
                                lab.setChanged();
                                status(p, lab);
                                return ItemInteractionResult.SUCCESS;
                            }
                        }
                    }
                    return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
                }
                return ItemInteractionResult.sidedSuccess(level.isClientSide);
            }
            default -> {
                return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
            }
        }
    }
}
