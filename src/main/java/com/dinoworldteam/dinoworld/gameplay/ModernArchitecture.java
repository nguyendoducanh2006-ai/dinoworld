package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.entity.Dinosaur;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.IronBarsBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.TransparentBlock;
import net.minecraft.world.level.block.WaterloggedTransparentBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.block.state.properties.DoorHingeSide;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

public final class ModernArchitecture {
    private static final VoxelShape FENCE_POST_SHAPE = Block.box(5, 0, 5, 11, 16, 11);

    private ModernArchitecture() {}

    public static Block block(String name, String kind) {
        return switch (kind) {
            case "fence_post" -> new ElectricFencePostBlock();
            case "electric_fence" -> new ElectricFenceBlock();
            case "reinforced_glass" -> new TransparentBlock(BlockBehaviour.Properties.ofFullCopy(Blocks.GLASS)
                    .strength(4.5F, 60.0F)
                    .requiresCorrectToolForDrops()
                    .noOcclusion()
                    .isValidSpawn(Blocks::never)
                    .isRedstoneConductor((s, g, p) -> false)
                    .isSuffocating((s, g, p) -> false)
                    .isViewBlocking((s, g, p) -> false));
            case "reinforced_pane" -> new IronBarsBlock(BlockBehaviour.Properties.ofFullCopy(Blocks.GLASS_PANE)
                    .strength(4.0F, 48.0F)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.GLASS)
                    .noOcclusion());
            case "light" -> new Block(BlockBehaviour.Properties.ofFullCopy(Blocks.SEA_LANTERN)
                    .strength(3.0F, 18.0F)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.GLASS)
                    .lightLevel(s -> 15));
            case "grate" -> new WaterloggedTransparentBlock(BlockBehaviour.Properties.ofFullCopy(Blocks.IRON_BLOCK)
                    .strength(4.5F, 36.0F)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.METAL)
                    .noOcclusion()
                    .isValidSpawn(Blocks::never)
                    .isRedstoneConductor((s, g, p) -> false)
                    .isSuffocating((s, g, p) -> false)
                    .isViewBlocking((s, g, p) -> false));
            case "auto_door" -> new AutoSlidingDoorBlock(BlockBehaviour.Properties.of()
                    .strength(4.0F, 36.0F)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.GLASS)
                    .noOcclusion()
                    .lightLevel(s -> 5));
            case "blast_door" -> new SlidingDoorBlock(BlockBehaviour.Properties.of()
                    .strength(8.0F, 120.0F)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.NETHERITE_BLOCK)
                    .noOcclusion()
                    .lightLevel(s -> 4));
            case "modern_door" -> new DoorBlock(BlockSetType.COPPER, BlockBehaviour.Properties.of()
                    .strength(3.5F, 24.0F)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.GLASS)
                    .noOcclusion());
            case "lab_door" -> new DoorBlock(BlockSetType.COPPER, BlockBehaviour.Properties.of()
                    .strength(4.5F, 36.0F)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.METAL)
                    .noOcclusion());
            default -> {
                float hardness = name.equals("containment_concrete") ? 4.5F
                        : (name.equals("hazard_warning_block") ? 4.0F : 3.5F);
                float resistance = name.equals("containment_concrete") ? 48.0F
                        : (name.equals("hazard_warning_block") ? 36.0F : 24.0F);
                SoundType sound = name.equals("hazard_warning_block") ? SoundType.METAL
                        : (name.equals("containment_concrete") ? SoundType.STONE : SoundType.DEEPSLATE_TILES);
                yield new Block(BlockBehaviour.Properties.ofFullCopy(Blocks.QUARTZ_BLOCK)
                        .strength(hardness, resistance)
                        .requiresCorrectToolForDrops()
                        .sound(sound));
            }
        };
    }

    private static final class ElectricFencePostBlock extends Block {
        ElectricFencePostBlock() {
            super(BlockBehaviour.Properties.ofFullCopy(Blocks.IRON_BLOCK)
                    .strength(6.0F, 36.0F)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.METAL)
                    .noOcclusion()
                    .lightLevel(s -> 6));
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
            return FENCE_POST_SHAPE;
        }
    }

    private static final class ElectricFenceBlock extends IronBarsBlock {
        private static final VoxelShape CORE_COL = Block.box(7.35, 0, 7.35, 8.65, 16, 8.65);
        private static final VoxelShape NORTH_COL = Block.box(7.35, 0, 0.2, 8.65, 16, 8.0);
        private static final VoxelShape SOUTH_COL = Block.box(7.35, 0, 8.0, 8.65, 16, 15.8);
        private static final VoxelShape WEST_COL = Block.box(0.2, 0, 7.35, 8.0, 16, 8.65);
        private static final VoxelShape EAST_COL = Block.box(8.0, 0, 7.35, 15.8, 16, 8.65);

        ElectricFenceBlock() {
            super(BlockBehaviour.Properties.ofFullCopy(Blocks.IRON_BARS)
                    .strength(5.0F, 36.0F)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.METAL)
                    .noOcclusion()
                    .lightLevel(s -> 4));
        }

        @Override
        protected boolean skipRendering(BlockState state, BlockState other, Direction side) {
            return false;
        }

        @Override
        protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
            VoxelShape shape = CORE_COL;
            if (state.getValue(NORTH)) shape = Shapes.or(shape, NORTH_COL);
            if (state.getValue(SOUTH)) shape = Shapes.or(shape, SOUTH_COL);
            if (state.getValue(WEST)) shape = Shapes.or(shape, WEST_COL);
            if (state.getValue(EAST)) shape = Shapes.or(shape, EAST_COL);
            return shape;
        }

        @Override
        protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity) {
            if (level.isClientSide || !(entity instanceof LivingEntity living)) return;
            if (living instanceof Player player && (player.isSpectator() || player.isShiftKeyDown())) return;

            long now = level.getGameTime();
            var data = com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(living);
            if (now - data.getLong("DwFenceShockTick") < 20L) return;
            data.putLong("DwFenceShockTick", now);

            double dx = living.getX() - (pos.getX() + 0.5);
            double dz = living.getZ() - (pos.getZ() + 0.5);
            double dist = Math.hypot(dx, dz);
            if (dist < 1e-4) {
                dx = 0.0;
                dz = 1.0;
                dist = 1.0;
            }
            living.setDeltaMovement((dx / dist) * 0.38, Math.max(0.14, living.getDeltaMovement().y), (dz / dist) * 0.38);
            living.hurtMarked = true;

            if (!(living instanceof Dinosaur dino && dino.owner() != null)) {
                living.hurt(level.damageSources().lightningBolt(), 2.0F);
            }

            if (level instanceof ServerLevel sl) {
                sl.sendParticles(ParticleTypes.ELECTRIC_SPARK, living.getX(), pos.getY() + 0.75, living.getZ(), 6, 0.22, 0.25, 0.22, 0.04);
                sl.playSound(null, pos, SoundEvents.REDSTONE_TORCH_BURNOUT, SoundSource.BLOCKS, 0.35F, 1.85F);
            }
        }

        @Override
        public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
            if (random.nextInt(10) == 0) {
                double x = pos.getX() + 0.25 + random.nextDouble() * 0.5;
                double y = pos.getY() + 0.2 + random.nextDouble() * 0.7;
                double z = pos.getZ() + 0.25 + random.nextDouble() * 0.5;
                level.addParticle(ParticleTypes.ELECTRIC_SPARK, x, y, z, 0.0, 0.02, 0.0);
            }
        }
    }

    public static class SlidingDoorBlock extends DoorBlock {
        private static final VoxelShape CLOSED_NS = Block.box(0, 0, 6, 16, 16, 10);
        private static final VoxelShape CLOSED_EW = Block.box(6, 0, 0, 10, 16, 16);
        private static final VoxelShape OPEN_WEST = Block.box(0, 0, 6, 3, 16, 10);
        private static final VoxelShape OPEN_EAST = Block.box(13, 0, 6, 16, 16, 10);
        private static final VoxelShape OPEN_NORTH = Block.box(6, 0, 0, 10, 16, 3);
        private static final VoxelShape OPEN_SOUTH = Block.box(6, 0, 13, 10, 16, 16);

        SlidingDoorBlock(BlockBehaviour.Properties properties) {
            super(BlockSetType.COPPER, properties);
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
            Direction dir = state.getValue(FACING);
            if (!state.getValue(OPEN)) {
                return dir.getAxis() == Direction.Axis.Z ? CLOSED_NS : CLOSED_EW;
            }
            Direction pocket = state.getValue(HINGE) == DoorHingeSide.LEFT
                    ? dir.getCounterClockWise()
                    : dir.getClockWise();
            return switch (pocket) {
                case WEST -> OPEN_WEST;
                case EAST -> OPEN_EAST;
                case NORTH -> OPEN_NORTH;
                default -> OPEN_SOUTH;
            };
        }

        @Override
        protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
            return state.getValue(OPEN) ? Shapes.empty() : getShape(state, level, pos, ctx);
        }
    }

    public static final class AutoSlidingDoorBlock extends SlidingDoorBlock implements EntityBlock {
        AutoSlidingDoorBlock(BlockBehaviour.Properties properties) {
            super(properties);
        }

        @Override
        public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
            return state.getValue(HALF) == DoubleBlockHalf.LOWER ? new AutoDoorEntity(pos, state) : null;
        }

        @Override
        public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
            return !level.isClientSide && state.getValue(HALF) == DoubleBlockHalf.LOWER
                    ? (l, p, s, be) -> AutoDoorEntity.tick((ServerLevel) l, p, s, (AutoDoorEntity) be)
                    : null;
        }
    }

    public static final class AutoDoorEntity extends BlockEntity {
        private int holdTicks;

        public AutoDoorEntity(BlockPos pos, BlockState state) {
            super(Expansion.AUTO_DOOR_BE.get(), pos, state);
        }

        public static void tick(ServerLevel level, BlockPos pos, BlockState state, AutoDoorEntity be) {
            if (level.getGameTime() % 4 != 0) return;
            be.stepProximity(level, pos, state);
        }

        public void stepProximity(ServerLevel level, BlockPos pos, BlockState state) {
            boolean near = level.hasNearbyAlivePlayer(pos.getX() + 0.5, pos.getY() + 1.0, pos.getZ() + 0.5, 3.4);
            boolean powered = level.hasNeighborSignal(pos) || level.hasNeighborSignal(pos.above());
            if (near || powered) {
                holdTicks = 3;
                if (!state.getValue(DoorBlock.OPEN)) {
                    ((DoorBlock) state.getBlock()).setOpen(null, level, state, pos, true);
                }
            } else if (holdTicks > 0) {
                holdTicks--;
            } else if (state.getValue(DoorBlock.OPEN)) {
                ((DoorBlock) state.getBlock()).setOpen(null, level, state, pos, false);
            }
        }
    }
}
