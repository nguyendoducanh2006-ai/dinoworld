package com.dinoworldteam.dinoworld.splicer;
import java.util.*;
import com.google.gson.*;
import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.core.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.*;
import net.minecraft.util.profiling.ProfilerFiller;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.*;
import net.neoforged.neoforge.event.AddReloadListenerEvent;

public class DnaSplicer extends Block {
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;
    private static final VoxelShape SPLICER_SHAPE = Block.box(1, 0, 1, 15, 15, 15);
    public DnaSplicer(Properties properties){super(properties);registerDefaultState(defaultBlockState().setValue(FACING,Direction.NORTH));}
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> builder){builder.add(FACING);}
    @Override public BlockState getStateForPlacement(BlockPlaceContext ctx){return defaultBlockState().setValue(FACING,ctx.getHorizontalDirection().getOpposite());}
    @Override protected BlockState rotate(BlockState state,Rotation rot){return state.setValue(FACING,rot.rotate(state.getValue(FACING)));}
    @Override protected BlockState mirror(BlockState state,Mirror mirror){return state.rotate(mirror.getRotation(state.getValue(FACING)));}
    @Override protected VoxelShape getShape(BlockState state,BlockGetter level,BlockPos pos,CollisionContext ctx){return SPLICER_SHAPE;}
    private record Pair(Item a, Item b) {
        static Pair of(Item a,Item b){return BuiltInRegistries.ITEM.getId(a)<BuiltInRegistries.ITEM.getId(b)?new Pair(a,b):new Pair(b,a);}
    }
    private static volatile Map<Pair,Item> recipes=Map.of();
    public static Item lookup(Item a,Item b){return recipes.get(Pair.of(a,b));}
    public static void registerRecipes(AddReloadListenerEvent event){
        event.addListener(new SimpleJsonResourceReloadListener(new Gson(),"recipes/dna_splicer"){
            @Override protected void apply(Map<ResourceLocation,JsonElement> data,ResourceManager manager,ProfilerFiller profiler){
                Map<Pair,Item> next=new HashMap<>();
                data.forEach((id,value)->{
                    var json=value.getAsJsonObject();var parents=json.getAsJsonArray("parents");
                    if(parents.size()!=2)throw new IllegalArgumentException("Expected two parents in "+id);
                    var pair=Pair.of(item(parents.get(0)),item(parents.get(1)));
                    if(next.put(pair,item(json.get("result")))!=null)throw new IllegalArgumentException("Duplicate parent pair in "+id);
                });
                recipes=Map.copyOf(next);
            }
            private Item item(JsonElement value){return BuiltInRegistries.ITEM.getOptional(ResourceLocation.parse(value.getAsString())).orElseThrow();}
        });
    }
    @Override protected ItemInteractionResult useItemOn(ItemStack stack,BlockState state,Level level,BlockPos pos,Player player,InteractionHand hand,BlockHitResult hit){
        if(hand!=InteractionHand.MAIN_HAND)return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        if(this==com.dinoworldteam.dinoworld.registry.DinoRegistry.SPLICER.get()){player.displayClientMessage(Component.translatable("msg.dinoworld.upgrade_chamber"),true);return ItemInteractionResult.FAIL;}
        var a=player.getMainHandItem();var b=player.getOffhandItem();
        if(!level.isClientSide){
            var product=recipes.get(Pair.of(a.getItem(),b.getItem()));
            if(product==null){player.displayClientMessage(Component.translatable("message.dinoworld.invalid_pair"),true);}
            else if(!player.isCreative() && !player.getInventory().contains(new ItemStack(Items.AMETHYST_SHARD))){
                player.displayClientMessage(Component.translatable("msg.dinoworld.catalyst"),true);
            } else {
                if(!player.isCreative())player.getInventory().clearOrCountMatchingItems(s->s.is(Items.AMETHYST_SHARD),1,player.inventoryMenu.getCraftSlots());
                if(player instanceof net.minecraft.server.level.ServerPlayer sp){
                    com.dinoworldteam.dinoworld.gameplay.Expansion.award(sp,"splice");
                    String id=BuiltInRegistries.ITEM.getKey(product).getPath();
                    if(id.equals("indoraptor_embryo")||id.equals("monostegotops_embryo"))com.dinoworldteam.dinoworld.gameplay.Expansion.award(sp,"superhybrid");
                }
                a.consume(1,player);b.consume(1,player);var out=new ItemStack(product);if(!player.addItem(out))player.drop(out,false);}
        }
        return ItemInteractionResult.sidedSuccess(level.isClientSide);
    }
}