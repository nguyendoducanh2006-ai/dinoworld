package com.dinoworldteam.dinoworld.registry;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.entity.*;
import com.dinoworldteam.dinoworld.gameplay.Expansion;
import com.dinoworldteam.dinoworld.splicer.DnaSplicer;
import java.util.*;
import java.util.function.Consumer;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.*;
import net.minecraft.world.item.*;
import net.minecraft.world.level.ItemLike;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.levelgen.Heightmap;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import com.dinoworldteam.dinoworld.mixin.SpawnPlacementsInvoker;

public final class DinoRegistry {
    static final FabricDeferred<EntityType<?>> TYPES=FabricDeferred.create(BuiltInRegistries.ENTITY_TYPE,DinoWorld.ID);
    static final FabricDeferred<Item> ITEMS=FabricDeferred.create(BuiltInRegistries.ITEM,DinoWorld.ID);
    static final FabricDeferred<Block> BLOCKS=FabricDeferred.create(BuiltInRegistries.BLOCK,DinoWorld.ID);
    public static final FabricDeferred.Entry<DnaSplicer> SPLICER=BLOCKS.register("dna_splicer",()->new DnaSplicer(BlockBehaviour.Properties.ofFullCopy(Blocks.IRON_BLOCK).noOcclusion()));
    static final FabricDeferred.Entry<BlockItem> MACHINE=ITEMS.register("dna_splicer",()->new BlockItem(SPLICER.get(),new Item.Properties()));
    public record Entry(Species species,FabricDeferred.Entry<EntityType<Dinosaur>> type,
        FabricDeferred.Entry<SpawnEggItem> egg, FabricDeferred.Entry<Item> dna, FabricDeferred.Entry<IncubationItem> embryo, FabricDeferred.Entry<IncubationItem> naturalEgg){}
    public static final List<Entry> ENTRIES=Species.load().stream().map(DinoRegistry::define).toList();
    static final FabricDeferred<CreativeModeTab> TABS=FabricDeferred.create(BuiltInRegistries.CREATIVE_MODE_TAB,DinoWorld.ID);
    public static final FabricDeferred.Entry<CreativeModeTab> TAB=TABS.register("dinoworld",()->FabricItemGroup.builder()
            .title(Component.translatable("itemGroup.dinoworld.main"))
            .icon(()->new ItemStack(ENTRIES.stream().filter(e->e.species().id().equals("t_rex")).findFirst().orElseThrow().egg().get()))
            .displayItems((params,out)->populateTab(out))
            .build());
    private static Entry define(Species s){
        EntityType.EntityFactory<Dinosaur> factory=switch(s.habitat()){
            case "aquatic" -> (t,l)->new PrehistoricAquaticEntity(t,l,s);
            case "semi_aquatic" -> (t,l)->new PrehistoricSemiAquaticEntity(t,l,s);
            case "flying" -> (t,l)->new PrehistoricFlyingEntity(t,l,s);
            default -> s.group().equals("ArthropodLandAI")?(t,l)->new PrehistoricArthropodEntity(t,l,s):
                    s.predator()?(t,l)->new Theropod(t,l,s):(t,l)->new LargeHerbivore(t,l,s);
        };
        var category=s.habitat().equals("aquatic")?MobCategory.WATER_CREATURE:MobCategory.CREATURE;
        // Fabric accepts a null vanilla DataFixer key for custom entities. The registry assigns their IDs.
        var type=TYPES.register(s.id(),()->EntityType.Builder.of(factory,category).sized(s.hitbox().width(),s.hitbox().height())
                .clientTrackingRange(12).build(null));
        var egg=ITEMS.register(s.id()+"_spawn_egg",()->new SpawnEggItem(type.get(),0xFFFFFF,0xFFFFFF,new Item.Properties()));
        return new Entry(s,type,egg,ITEMS.register(s.id()+"_dna",()->new Item(new Item.Properties())),ITEMS.register(s.id()+"_embryo",()->new IncubationItem(type)),ITEMS.register(s.id()+"_egg",()->new IncubationItem(type)));
    }
    public static void register(){
        BLOCKS.register();TYPES.register();ITEMS.register();TABS.register();
        attributes();placements();
    }
    private static void attributes(){ENTRIES.forEach(s->FabricDefaultAttributeRegistry.register(s.type.get(),Dinosaur.attributes(s.species)));}
    private static void placements(){
        for(var entry:ENTRIES){
            var s=entry.species;
            boolean water=s.habitat().equals("aquatic"), amphibious=s.habitat().equals("semi_aquatic");
            SpawnPlacementsInvoker.dinoworld$register(entry.type.get(),water?SpawnPlacementTypes.IN_WATER:amphibious?SpawnPlacementTypes.NO_RESTRICTIONS:SpawnPlacementTypes.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,(type,level,reason,pos,random)->{
                    if(reason!=MobSpawnType.NATURAL && reason!=MobSpawnType.CHUNK_GENERATION)return true;
                    if(s.hybrid()!=null)return false;
                    if(water || amphibious && level.getFluidState(pos).is(FluidTags.WATER))
                        return level.getFluidState(pos).is(FluidTags.WATER) && level.getFluidState(pos.above()).is(FluidTags.WATER);
                    var ground=level.getBlockState(pos.below());
                    if (EraEcology.inEra(level.getLevel())) {
                        if (amphibious && !EraEcology.nearPool(level,pos)) return false;
                        if (s.habitat().equals("land")
                                && !EraEcology.landSpawnSurface(ground,level.getFluidState(pos).isEmpty())) return false;
                        if (!s.habitat().equals("flying")
                                && (ground.is(net.minecraft.tags.BlockTags.LOGS) || ground.is(net.minecraft.tags.BlockTags.LEAVES))) return false;
                    }
                    return ground.isFaceSturdy(level,pos.below(),net.minecraft.core.Direction.UP)
                        && (s.id().equals("pulmonoscorpius") || s.id().equals("troodon") || level.getRawBrightness(pos,0)>7);
                });
        }
    }
    private static void populateTab(CreativeModeTab.Output out){
        var seen=new LinkedHashSet<Item>();
        Consumer<ItemLike> add=item->{if(item!=null){var i=item.asItem();if(i!=Items.AIR && seen.add(i))out.accept(i);}};
        add.accept(Expansion.item("guidebook"));
        // 1. Machines & time travel device
        for(var id:List.of("dna_analyzer","archaeology_analyzer","egg_incubator","dna_splicer","hybrid_splicing_chamber","food_synthesizer","feeder","time_machine"))
            add.accept(BuiltInRegistries.ITEM.get(DinoWorld.id(id)));
        // 1b. Modern dinosaur enclosure, research lab & door blocks
        var buildingKinds=Set.of("fence_post","electric_fence","reinforced_glass","reinforced_pane","building","light","grate","auto_door","modern_door","blast_door","lab_door");
        Expansion.CONFIG.blocks().forEach((id,def)->{if(buildingKinds.contains(def.kind()))add.accept(Expansion.item(id));});
        // 2. Field scanner, tranq weapons, taming treats & portal cores first, then remaining gameplay items
        for(var id:List.of("field_scanner_book","basic_tranq_rifle","apex_tranq_rifle","tranq_dart","apex_tranq_dart",
                "dna_syringe","dino_whistle","dino_medkit","dino_stimulant","dino_cryo_pod","dino_tracker_collar",
                "basic_taming_treat","amber_taming_treat","glacial_taming_treat","apex_taming_treat",
                "growth_serum","stunt_elixir","dino_saddle",
                "mesozoic_portal_key","ice_age_portal_key","ancient_explorer_map","ancient_map_fragment"))
            add.accept(Expansion.item(id));
        Expansion.CONFIG.items().keySet().forEach(id->add.accept(Expansion.item(id)));
        // 3. Fossil ores & prehistoric geology blocks
        Expansion.CONFIG.blocks().forEach((id,def)->{if(def.kind().equals("ore")||def.kind().equals("rock"))add.accept(Expansion.item(id));});
        // 4. Prehistoric trees & flora
        Expansion.CONFIG.blocks().forEach((id,def)->{if(Set.of("log","planks","leaves","sapling","plant","aquatic_plant").contains(def.kind()))add.accept(Expansion.item(id));});
        // 5. All 127 species grouped by item family (Spawn Egg -> DNA -> Embryo -> Natural Egg)
        ENTRIES.forEach(e->add.accept(e.egg().get()));
        ENTRIES.forEach(e->add.accept(e.dna().get()));
        ENTRIES.forEach(e->add.accept(e.embryo().get()));
        ENTRIES.forEach(e->add.accept(e.naturalEgg().get()));
        // 6. Safeguard for any future registered mod items
        ITEMS.getEntries().forEach(i->add.accept(i.get()));
        Expansion.ITEMS.getEntries().forEach(i->add.accept(i.get()));
    }
}
