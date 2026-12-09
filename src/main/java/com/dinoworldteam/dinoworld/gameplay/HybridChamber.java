package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.splicer.DnaSplicer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.*;

public final class HybridChamber extends DnaSplicer implements EntityBlock {
    public static final EnumProperty<DoubleBlockHalf> HALF = BlockStateProperties.DOUBLE_BLOCK_HALF;
    private static final VoxelShape FULL_SHAPE = Block.box(0, 0, 0, 16, 16, 16);

    public HybridChamber(Properties properties) {
        super(properties);
        registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH).setValue(HALF, DoubleBlockHalf.LOWER));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(HALF);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
        var upper = ctx.getClickedPos().above();
        return !ctx.getLevel().isOutsideBuildHeight(upper) && ctx.getLevel().getBlockState(upper).canBeReplaced(ctx)
                ? defaultBlockState().setValue(FACING, ctx.getHorizontalDirection().getOpposite()).setValue(HALF, DoubleBlockHalf.LOWER)
                : null;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
        return FULL_SHAPE;
    }

    @Override
    public void setPlacedBy(Level world, BlockPos pos, BlockState state, LivingEntity placer, ItemStack stack) {
        world.setBlockAndUpdate(pos.above(), state.setValue(HALF, DoubleBlockHalf.UPPER));
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction side, BlockState other, LevelAccessor world, BlockPos pos, BlockPos neighbor) {
        var half = state.getValue(HALF);
        var joint = half == DoubleBlockHalf.LOWER ? Direction.UP : Direction.DOWN;
        if (side == joint && (!other.is(this) || other.getValue(HALF) == half)) return Blocks.AIR.defaultBlockState();
        return super.updateShape(state, side, other, world, pos, neighbor);
    }

    @Override
    public BlockState playerWillDestroy(Level world, BlockPos pos, BlockState state, Player player) {
        if (!world.isClientSide && (player.isCreative() || !player.hasCorrectToolForDrops(state, world, pos))) {
            if (state.getValue(HALF) == DoubleBlockHalf.UPPER && world.getBlockState(pos.below()).is(this)) {
                if (world.getBlockEntity(pos.below()) instanceof LabStorage lab) {
                    Containers.dropContents(world, pos.below(), lab);
                    lab.dropMutagen(world, pos.below());
                }
                world.setBlock(pos.below(), Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL | Block.UPDATE_SUPPRESS_DROPS);
            }
        }
        return super.playerWillDestroy(world, pos, state, player);
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return state.getValue(HALF) == DoubleBlockHalf.LOWER ? new LabStorage(pos, state) : null;
    }

    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level world, BlockState state, BlockEntityType<T> type) {
        return !world.isClientSide && state.getValue(HALF) == DoubleBlockHalf.LOWER
                ? (l, p, s, be) -> ((LabStorage) be).tick((ServerLevel) l)
                : null;
    }

    @Override
    protected void onRemove(BlockState old, Level level, BlockPos pos, BlockState next, boolean moved) {
        if (old.getBlock() != next.getBlock()
                && old.getValue(HALF) == DoubleBlockHalf.LOWER
                && level.getBlockEntity(pos) instanceof LabStorage lab) {
            Containers.dropContents(level, pos, lab);
            lab.dropMutagen(level, pos);
        }
        super.onRemove(old, level, pos, next, moved);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        var base = state.getValue(HALF) == DoubleBlockHalf.UPPER ? pos.below() : pos;
        if (!level.isClientSide && level.getBlockEntity(base) instanceof LabStorage lab && player instanceof ServerPlayer sp) {
            lab.setOperator(sp);
            sp.openMenu(lab, buf -> {
                buf.writeBlockPos(base);
                buf.writeUtf(lab.machineId());
            });
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
        if (hand == InteractionHand.MAIN_HAND
                && LabStorage.isAnyDna(player.getMainHandItem())
                && LabStorage.isAnyDna(player.getOffhandItem())) {
            return super.useItemOn(stack, state, level, pos, player, hand, hit);
        }
        return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
    }
}
