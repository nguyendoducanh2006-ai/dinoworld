package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.entity.Dinosaur;
import java.util.UUID;
import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.material.*;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.*;

/** One stored clutch per nest. No ticking block entity or random species roll. */
public final class BroodNest extends Block implements EntityBlock, SimpleWaterloggedBlock {
    public static final String ID="brood_nest";
    private static final VoxelShape SHAPE=Block.box(1,0,1,15,5,15);

    public BroodNest() {
        super(Properties.ofFullCopy(Blocks.HAY_BLOCK).noOcclusion().sound(SoundType.GRASS));
        registerDefaultState(defaultBlockState().setValue(BlockStateProperties.WATERLOGGED,false)
                .setValue(ExplorationSites.HARVESTED,true));
    }
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> b) {
        b.add(BlockStateProperties.WATERLOGGED,ExplorationSites.HARVESTED);
    }
    @Override protected VoxelShape getShape(BlockState state,BlockGetter world,BlockPos pos,CollisionContext ctx) {
        return SHAPE;
    }
    @Override public BlockState getStateForPlacement(BlockPlaceContext ctx) {
        return defaultBlockState().setValue(BlockStateProperties.WATERLOGGED,
                ctx.getLevel().getFluidState(ctx.getClickedPos()).getType()==Fluids.WATER);
    }
    @Override protected FluidState getFluidState(BlockState state) {
        return state.getValue(BlockStateProperties.WATERLOGGED) ? Fluids.WATER.getSource(false) : super.getFluidState(state);
    }
    @Override protected BlockState updateShape(BlockState state,Direction side,BlockState other,LevelAccessor world,BlockPos pos,BlockPos near) {
        if (state.getValue(BlockStateProperties.WATERLOGGED))
            world.scheduleTick(pos,Fluids.WATER,Fluids.WATER.getTickDelay(world));
        return super.updateShape(state,side,other,world,pos,near);
    }
    @Override public BlockEntity newBlockEntity(BlockPos pos,BlockState state) { return new Contents(pos,state); }
    @Override public void setPlacedBy(Level world,BlockPos pos,BlockState state,LivingEntity placer,ItemStack stack) {
        if (placer instanceof Player && world.getBlockEntity(pos) instanceof Contents nest) {
            nest.owner=placer.getUUID();
            nest.setChanged();
        }
    }
    @Override protected InteractionResult useWithoutItem(BlockState state,Level world,BlockPos pos,Player player,BlockHitResult hit) {
        if (world instanceof ServerLevel level && world.getBlockEntity(pos) instanceof Contents nest)
            nest.collect(level,player);
        return InteractionResult.sidedSuccess(world.isClientSide);
    }
    @Override protected float getDestroyProgress(BlockState state,Player player,BlockGetter world,BlockPos pos) {
        if (world.getBlockEntity(pos) instanceof Contents nest && nest.owner!=null
                && !nest.owner.equals(player.getUUID()) && !player.isCreative()) return 0;
        return super.getDestroyProgress(state,player,world,pos);
    }
    @Override protected void onRemove(BlockState state,Level world,BlockPos pos,BlockState next,boolean moving) {
        if (!next.is(this) && world instanceof ServerLevel level && world.getBlockEntity(pos) instanceof Contents nest
                && !nest.egg.isEmpty()) {
            popResource(level,pos,nest.egg);
            nest.egg=ItemStack.EMPTY;
        }
        super.onRemove(state,world,pos,next,moving);
    }
    @Override protected void tick(BlockState state,ServerLevel level,BlockPos pos,RandomSource random) {
        if (level.getBlockEntity(pos) instanceof Contents nest && nest.owner==null) {
            nest.egg=ItemStack.EMPTY;
            level.removeBlock(pos,false);
        }
    }

    public static final class Contents extends BlockEntity {
        private ItemStack egg=ItemStack.EMPTY;
        private UUID owner;
        private UUID mother;
        private UUID father;

        Contents(BlockPos pos,BlockState state) { super(ExplorationSites.BROOD.get(),pos,state); }
        public boolean available(UUID breeder,boolean aquatic) {
            return !isRemoved() && egg.isEmpty() && java.util.Objects.equals(owner,breeder)
                    && getBlockState().getValue(BlockStateProperties.WATERLOGGED)==aquatic;
        }
        public boolean incubatingFor(Dinosaur animal) {
            return !egg.isEmpty() && (animal.getUUID().equals(mother) || animal.getUUID().equals(father));
        }
        public boolean lay(ServerLevel world,Dinosaur female,Dinosaur male,ItemStack output) {
            if (output.isEmpty() || !available(female.owner(),female.species().habitat().equals("aquatic"))) return false;
            egg=output.copyWithCount(1);
            mother=female.getUUID();
            father=male.getUUID();
            world.setBlockAndUpdate(worldPosition,getBlockState().setValue(ExplorationSites.HARVESTED,false));
            if (owner==null) world.scheduleTick(worldPosition,getBlockState().getBlock(),24000);
            setChanged();
            return true;
        }
        private void collect(ServerLevel world, Player player) {
            if (owner!=null && !owner.equals(player.getUUID())) {
                player.displayClientMessage(Component.translatable("wildlife.dinoworld.private"),true);
                return;
            }
            if (egg.isEmpty()) {
                player.displayClientMessage(Component.translatable("wildlife.dinoworld.empty"),true);
                return;
            }
            ItemStack stack=egg;
            egg=ItemStack.EMPTY;
            setChanged();
            if (owner==null) {
                for (UUID id:new UUID[]{mother,father}) {
                    if (id!=null && world.getEntity(id) instanceof Dinosaur guard && guard.isAlive()
                            && guard.owner()==null && !guard.isNoAi() && !guard.museum()
                            && guard.distanceToSqr(player)<24*24 && !player.isCreative() && !player.isSpectator()) {
                        guard.perform("roar","threat_display","call");
                        guard.setTarget(player);
                    }
                }
                world.removeBlock(worldPosition,false);
            } else {
                world.setBlockAndUpdate(worldPosition,getBlockState().setValue(ExplorationSites.HARVESTED,true));
            }
            player.displayClientMessage(Component.translatable("wildlife.dinoworld.collected",stack.getHoverName()),true);
            if (!player.addItem(stack)) player.drop(stack,false);
        }
        @Override protected void saveAdditional(CompoundTag n,HolderLookup.Provider regs) {
            super.saveAdditional(n,regs);
            if (!egg.isEmpty()) n.put("Offspring",egg.save(regs));
            if (owner!=null) n.putUUID("Keeper",owner);
            if (mother!=null) n.putUUID("Mother",mother);
            if (father!=null) n.putUUID("Father",father);
        }
        @Override protected void loadAdditional(CompoundTag n,HolderLookup.Provider regs) {
            super.loadAdditional(n,regs);
            egg=ItemStack.parseOptional(regs,n.getCompound("Offspring"));
            owner=n.hasUUID("Keeper")?n.getUUID("Keeper"):null;
            mother=n.hasUUID("Mother")?n.getUUID("Mother"):null;
            father=n.hasUUID("Father")?n.getUUID("Father"):null;
        }
    }
}