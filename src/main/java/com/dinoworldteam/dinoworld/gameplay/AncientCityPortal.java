package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.core.*;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.*;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.shapes.*;

/** Uses the existing 22x8 reinforced-deepslate rectangle, including cities in old chunks. */
public final class AncientCityPortal {
    public static final int WIDTH=22, HEIGHT=8;
    public record Frame(BlockPos origin, Direction.Axis axis) {
        public BlockPos at(int u,int y) {
            return axis==Direction.Axis.X ? origin.offset(u,y,0) : origin.offset(0,y,u);
        }
    }
    public static Block gate() { return BuiltInRegistries.BLOCK.get(DinoWorld.id("deep_dark_gate")); }

    public static Frame findFrame(Level world,BlockPos clicked) {
        if(!world.getBlockState(clicked).is(Blocks.REINFORCED_DEEPSLATE) && !world.getBlockState(clicked).is(gate()))return null;
        for(var axis:new Direction.Axis[]{Direction.Axis.X,Direction.Axis.Z})
            for(int y=0;y<HEIGHT;y++) for(int u=0;u<WIDTH;u++) {
                BlockPos origin=axis==Direction.Axis.X?clicked.offset(-u,-y,0):clicked.offset(0,-y,-u);
                Frame frame=new Frame(origin,axis);
                if(intact(world,frame))return frame;
            }
        return null;
    }

    public static boolean intact(Level world,Frame frame) {
        if(world.isOutsideBuildHeight(frame.origin()) || world.isOutsideBuildHeight(frame.at(WIDTH-1,HEIGHT-1))
                || !world.hasChunkAt(frame.origin()) || !world.hasChunkAt(frame.at(WIDTH-1,HEIGHT-1)))return false;
        for(int u=0;u<WIDTH;u++) {
            if(!world.getBlockState(frame.at(u,0)).is(Blocks.REINFORCED_DEEPSLATE)
                    || !world.getBlockState(frame.at(u,HEIGHT-1)).is(Blocks.REINFORCED_DEEPSLATE))return false;
        }
        for(int y=1;y<HEIGHT-1;y++) {
            if(!world.getBlockState(frame.at(0,y)).is(Blocks.REINFORCED_DEEPSLATE)
                    || !world.getBlockState(frame.at(WIDTH-1,y)).is(Blocks.REINFORCED_DEEPSLATE))return false;
        }
        return true;
    }

    public static final class KeyItem extends Item {
        public KeyItem(){super(new Properties().stacksTo(16).rarity(Rarity.EPIC));}
        @Override public InteractionResult useOn(UseOnContext ctx) {
            var world=ctx.getLevel();var player=ctx.getPlayer();
            if(player==null)return InteractionResult.FAIL;
            if(!world.dimension().equals(Level.OVERWORLD)) {
                player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_dimension"),true);return InteractionResult.FAIL;
            }
            if(world.isClientSide)return InteractionResult.SUCCESS;
            if(world.getServer().getLevel(DeepDarkRealm.KEY)==null) {
                player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_unavailable"),true);return InteractionResult.FAIL;
            }
            Frame f=findFrame(world,ctx.getClickedPos());
            boolean active=true;
            if(f!=null)for(int u=1;u<WIDTH-1;u++)for(int y=1;y<HEIGHT-1;y++) {
                var state=world.getBlockState(f.at(u,y));
                if(!state.isAir()&&!state.is(gate())) {
                    player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_invalid"),true);return InteractionResult.FAIL;
                }
                if(!state.is(gate()))active=false;
            }
            if(f==null) {
                player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_invalid"),true);return InteractionResult.FAIL;
            }
            if(active) {
                player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_active"),true);return InteractionResult.SUCCESS;
            }
            var state=gate().defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_AXIS,f.axis());
            for(int u=1;u<WIDTH-1;u++)for(int y=1;y<HEIGHT-1;y++)
                world.setBlock(f.at(u,y),state,Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE);
            if(!player.getAbilities().instabuild)ctx.getItemInHand().shrink(1);
            world.playSound(null,ctx.getClickedPos(),SoundEvents.END_PORTAL_SPAWN,SoundSource.BLOCKS,.7f,.65f);
            player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_open"),true);
            return InteractionResult.CONSUME;
        }
    }

    public static final class GateBlock extends Block {
        public GateBlock() {
            super(BlockBehaviour.Properties.ofFullCopy(Blocks.NETHER_PORTAL).noCollission().noOcclusion()
                    .lightLevel(s->7).strength(-1,3600000).noLootTable());
            registerDefaultState(defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_AXIS,Direction.Axis.X));
        }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> b){b.add(BlockStateProperties.HORIZONTAL_AXIS);}
        @Override protected BlockState rotate(BlockState s,Rotation r) {
            return r==Rotation.CLOCKWISE_90||r==Rotation.COUNTERCLOCKWISE_90
                    ?s.setValue(BlockStateProperties.HORIZONTAL_AXIS,s.getValue(BlockStateProperties.HORIZONTAL_AXIS)==Direction.Axis.X?Direction.Axis.Z:Direction.Axis.X):s;
        }
        @Override protected VoxelShape getShape(BlockState s,BlockGetter w,BlockPos p,CollisionContext c) {
            return s.getValue(BlockStateProperties.HORIZONTAL_AXIS)==Direction.Axis.X?Block.box(0,0,7,16,16,9):Block.box(7,0,0,9,16,16);
        }
        @Override protected BlockState updateShape(BlockState s,Direction side,BlockState next,LevelAccessor w,BlockPos p,BlockPos n) {
            if((side.getAxis()==Direction.Axis.Y||side.getAxis()==s.getValue(BlockStateProperties.HORIZONTAL_AXIS))
                    && !next.is(this)&&!next.is(Blocks.REINFORCED_DEEPSLATE))return Blocks.AIR.defaultBlockState();
            return super.updateShape(s,side,next,w,p,n);
        }
        @Override protected void entityInside(BlockState s,Level w,BlockPos pos,Entity e) {
            if(e instanceof ServerPlayer player&&!player.isOnPortalCooldown())DeepDarkRealm.travel(player);
        }
        @Override public void animateTick(BlockState s,Level w,BlockPos p,RandomSource r) {
            if(r.nextInt(12)==0)w.addParticle(ParticleTypes.SCULK_SOUL,p.getX()+r.nextDouble(),p.getY()+r.nextDouble(),p.getZ()+r.nextDouble(),0,.015,0);
        }
    }
}
