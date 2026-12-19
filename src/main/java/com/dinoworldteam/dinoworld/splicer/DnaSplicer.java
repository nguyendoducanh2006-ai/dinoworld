package com.dinoworldteam.dinoworld.splicer;
import com.dinoworldteam.dinoworld.gameplay.DinoConfig;
import java.util.*;
import com.google.gson.*;
import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.Expansion;
import com.dinoworldteam.dinoworld.gameplay.LabStorage;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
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
import net.fabricmc.fabric.api.resource.IdentifiableResourceReloadListener;
import net.fabricmc.fabric.api.resource.ResourceManagerHelper;
import net.minecraft.server.packs.PackType;

public class DnaSplicer extends Block {
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;
    private static final VoxelShape SPLICER_SHAPE = Block.box(1, 0, 1, 15, 15, 15);
    public DnaSplicer(Properties properties){super(properties);registerDefaultState(defaultBlockState().setValue(FACING,Direction.NORTH));}
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> builder){builder.add(FACING);}
    @Override public BlockState getStateForPlacement(BlockPlaceContext ctx){return defaultBlockState().setValue(FACING,ctx.getHorizontalDirection().getOpposite());}
    @Override protected BlockState rotate(BlockState state,Rotation rot){return state.setValue(FACING,rot.rotate(state.getValue(FACING)));}
    @Override protected BlockState mirror(BlockState state,Mirror mirror){return rotate(state, mirror.getRotation(state.getValue(FACING)));}
    @Override protected VoxelShape getShape(BlockState state,BlockGetter level,BlockPos pos,CollisionContext ctx){return SPLICER_SHAPE;}
    private record Pair(Item a, Item b) {
        static Pair of(Item a,Item b){return BuiltInRegistries.ITEM.getId(a)<BuiltInRegistries.ITEM.getId(b)?new Pair(a,b):new Pair(b,a);}
    }
    private static volatile Map<Pair,Item> recipes=Map.of();
    public static Item lookup(Item a,Item b){return recipes.get(Pair.of(a,b));}
    public static void registerRecipes(){
        ResourceManagerHelper.get(PackType.SERVER_DATA).registerReloadListener(new DnaSplicerReloadListener());
    }
    private static final class DnaSplicerReloadListener extends SimpleJsonResourceReloadListener implements IdentifiableResourceReloadListener {
        private static final ResourceLocation FABRIC_ID = DinoWorld.id("dna_splicer_recipes");
        DnaSplicerReloadListener(){super(new Gson(),"recipes/dna_splicer");}
        @Override public ResourceLocation getFabricId(){return FABRIC_ID;}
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
    }
    public static final int MUTAGEN_MIN = 30;
    public static final int MUTAGEN_MAX = 100;
    public static int rollMutagenCost(net.minecraft.util.RandomSource random) {
        return MUTAGEN_MIN + random.nextInt(MUTAGEN_MAX - MUTAGEN_MIN + 1);
    }
    @Override protected ItemInteractionResult useItemOn(ItemStack stack,BlockState state,Level level,BlockPos pos,Player player,InteractionHand hand,BlockHitResult hit){
        if(hand!=InteractionHand.MAIN_HAND)return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        if(this==com.dinoworldteam.dinoworld.registry.DinoRegistry.SPLICER.get()){player.displayClientMessage(Component.translatable("msg.dinoworld.upgrade_chamber"),true);return ItemInteractionResult.FAIL;}
        var a=player.getMainHandItem();var b=player.getOffhandItem();
        if(!level.isClientSide){
            var product=recipes.get(Pair.of(a.getItem(),b.getItem()));
            Item mutagen=Expansion.item("mutagen_dna");
            int have=0;
            if(!player.isCreative()){
                for(int i=0;i<player.getInventory().getContainerSize();i++){
                    ItemStack st=player.getInventory().getItem(i);
                    if(st.is(mutagen))have+=st.getCount();
                }
            }
            if(product==null){player.displayClientMessage(Component.translatable("message.dinoworld.invalid_pair"),true);}
            else if(!player.isCreative() && have<MUTAGEN_MIN){
                player.displayClientMessage(Component.translatable("msg.dinoworld.catalyst"),true);
            } else {
                int cost=player.isCreative()?0:rollMutagenCost(level.random);
                if(!player.isCreative() && have<cost){
                    player.displayClientMessage(Component.translatable("msg.dinoworld.mutagen_short",cost,have),true);
                    return ItemInteractionResult.FAIL;
                }
                if(!player.isCreative()){
                    player.getInventory().clearOrCountMatchingItems(s->s.is(mutagen),cost,player.inventoryMenu.getCraftSlots());
                }
                a.consume(1,player);b.consume(1,player);
                if(!LabStorage.disableRandomFailuresForTest && level.random.nextDouble()<DinoConfig.HYBRID.get()){
                    player.displayClientMessage(Component.translatable("msg.dinoworld.machine_failed"),true);
                    level.playSound(null,pos,SoundEvents.FIRE_EXTINGUISH,SoundSource.BLOCKS,0.75f,0.8f);
                    if(level instanceof net.minecraft.server.level.ServerLevel sl){
                        sl.sendParticles(ParticleTypes.SMOKE,pos.getX()+0.5,pos.getY()+1.1,pos.getZ()+0.5,14,0.3,0.3,0.3,0.03);
                    }
                    return ItemInteractionResult.SUCCESS;
                }
                if(player instanceof net.minecraft.server.level.ServerPlayer sp){
                    Expansion.award(sp,"splice");
                    String id=BuiltInRegistries.ITEM.getKey(product).getPath();
                    if(id.equals("indoraptor_embryo")||id.equals("monostegotops_embryo"))Expansion.award(sp,"superhybrid");
                }
                var out=new ItemStack(product);if(!player.addItem(out))player.drop(out,false);
            }
        }
        return ItemInteractionResult.sidedSuccess(level.isClientSide);
    }
}