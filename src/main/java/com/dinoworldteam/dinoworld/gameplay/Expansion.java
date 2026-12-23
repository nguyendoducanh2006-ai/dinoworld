package com.dinoworldteam.dinoworld.gameplay;
import java.util.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import com.google.gson.*;
import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.dinoworldteam.dinoworld.splicer.DnaSplicer;
import net.minecraft.core.registries.*;
import net.minecraft.world.item.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.level.block.state.BlockBehaviour;
import com.dinoworldteam.dinoworld.registry.FabricDeferred;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.screenhandler.v1.ExtendedScreenHandlerType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerPlayer;

public final class Expansion {
    public record Definition(String kind,String texture,String en,String vi){}
    public record Config(Map<String,Definition> items,Map<String,Definition> blocks,int incubationTicks,double fragmentChance,int feederRadius){}
    public static final Config CONFIG=load();
    public static final FabricDeferred<Block> BLOCKS=FabricDeferred.create(BuiltInRegistries.BLOCK,DinoWorld.ID);
    public static final FabricDeferred<Item> ITEMS=FabricDeferred.create(BuiltInRegistries.ITEM,DinoWorld.ID);
    private static final FabricDeferred<BlockEntityType<?>> ENTITIES=FabricDeferred.create(BuiltInRegistries.BLOCK_ENTITY_TYPE,DinoWorld.ID);
    private static final FabricDeferred<net.minecraft.world.inventory.MenuType<?>> MENUS=FabricDeferred.create(BuiltInRegistries.MENU,DinoWorld.ID);
    private static final List<FabricDeferred.Entry<? extends Block>> machines=new ArrayList<>();
    private static final List<FabricDeferred.Entry<? extends Block>> autoDoors=new ArrayList<>();
    public static final FabricDeferred.Entry<BlockEntityType<LabStorage>> STORAGE;
    public static final FabricDeferred.Entry<BlockEntityType<ModernArchitecture.AutoDoorEntity>> AUTO_DOOR_BE;
    public static final FabricDeferred.Entry<net.minecraft.world.inventory.MenuType<LabMenu>> LAB_MENU=MENUS.register("lab_machine",()->new ExtendedScreenHandlerType<>(LabMenu::new,LabMenuData.STREAM_CODEC));
    static {
        CONFIG.items.forEach((name,def)->ITEMS.register(name,()->makeItem(name,def)));
        CONFIG.blocks.forEach((name,def)->{
            var block=BLOCKS.register(name,()->makeBlock(name,def));
            if(!Set.of("gate","spike").contains(def.kind))ITEMS.register(name,()->new BlockItem(block.get(),new Item.Properties()));
            if(Set.of("machine","chamber","device").contains(def.kind))machines.add(block);
            if(def.kind.equals("auto_door"))autoDoors.add(block);
        });
        STORAGE=ENTITIES.register("lab_storage",()->BlockEntityType.Builder.of(LabStorage::new,machines.stream().map(FabricDeferred.Entry::get).toArray(Block[]::new)).build(null));
        AUTO_DOOR_BE=ENTITIES.register("auto_door",()->BlockEntityType.Builder.of(ModernArchitecture.AutoDoorEntity::new,autoDoors.stream().map(FabricDeferred.Entry::get).toArray(Block[]::new)).build(null));
    }
    private static Config load(){
        try(var reader=new InputStreamReader(Objects.requireNonNull(Expansion.class.getResourceAsStream("/dinoworld/gameplay.json")),StandardCharsets.UTF_8)){
            return new Gson().fromJson(reader,Config.class);
        }catch(IOException ex){throw new UncheckedIOException(ex);}
    }
    private static Item makeItem(String name,Definition def){
        if(def.kind.equals("bone_spear")||def.kind.equals("bone_sword"))return new BoneWeaponItem(def.kind.equals("bone_spear"));
        if(def.kind.equals("deep_dark_key"))return new AncientCityPortal.KeyItem();
        if(def.kind.equals("guide"))return new GuidebookItem();
        if(name.equals("field_scanner_book"))return new FieldScannerItem();
        if(name.equals("paleo_binoculars"))return WildVariantsAndScanner.makeScannerItem();
        if(EndgameBossGear.handlesItem(name))return EndgameBossGear.makeItem(name);
        if(ExplorationGearAndHazards.handlesItem(name))return ExplorationGearAndHazards.makeItem(name);
        if(KeeperGear.handlesItem(name))return KeeperGear.makeItem(name);
        if(name.equals("dino_saddle"))return new Item(new Item.Properties().stacksTo(1));
        if(def.kind.equals("tranq"))return new TranqItem(name.startsWith("apex"));
        return def.kind.equals("map")?new ExpeditionMap():new Item(new Item.Properties());
    }
    private static Block makeBlock(String name,Definition def){
        if(name.equals("deep_dark_gate"))return new AncientCityPortal.GateBlock();
        var properties=BlockBehaviour.Properties.ofFullCopy(def.kind.equals("ore")?Blocks.IRON_ORE:Blocks.IRON_BLOCK);
        if(Set.of("machine","chamber","device").contains(def.kind))properties=properties.noOcclusion();
        if(name.equals("hybrid_splicing_chamber"))properties=properties.lightLevel(s->9);
        else if(name.equals("time_machine"))properties=properties.lightLevel(s->8);
        else if(name.equals("egg_incubator"))properties=properties.lightLevel(s->7);
        else if(name.equals("dna_analyzer"))properties=properties.lightLevel(s->4);
        return switch(def.kind){
            case "log","leaves","planks","sapling","plant","aquatic_plant","rock"->Paleoflora.block(name,def.kind);
            case "fence_post","electric_fence","reinforced_glass","reinforced_pane","building","light","grate","auto_door","modern_door","blast_door","lab_door"->ModernArchitecture.block(name,def.kind);
            case "exploration_site"->ExplorationSites.block(name,properties);
            case "device","gate","spike"->TimeTravel.block(name,properties);
            case "ore"->new Block(properties.requiresCorrectToolForDrops()){
                @Override public void playerDestroy(net.minecraft.world.level.Level world,net.minecraft.world.entity.player.Player p,net.minecraft.core.BlockPos pos,net.minecraft.world.level.block.state.BlockState state,BlockEntity be,ItemStack tool){
                    super.playerDestroy(world,p,pos,state,be,tool);if(p instanceof ServerPlayer sp)award(sp,"excavate");
                }
            };
            case "machine"->new LabBlock(name,properties);
            case "chamber"->new HybridChamber(properties);
            default->new Block(properties);
        };
    }
    public static void register(){
        DeepDarkRealm.register();TimeTravel.register();BLOCKS.register();ITEMS.register();ENTITIES.register();MENUS.register();
        ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> {
            ServerPlayer sp = handler.getPlayer();
            var data = DinoPersistentData.get(sp);
            var saved = data.getCompound(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG);
            if (!saved.getBoolean("dw_guidebook_given")) {
                saved.putBoolean("dw_guidebook_given", true);
                data.put(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG, saved);
                var book = new ItemStack(item("guidebook"));
                if (!sp.getInventory().contains(book) && !sp.addItem(book)) sp.drop(book, false);
            }
        });
    }
    public static Item item(String name){return BuiltInRegistries.ITEM.get(DinoWorld.id(name));}
    public static void award(ServerPlayer player,String path){
        var a=player.server.getAdvancements().get(DinoWorld.id("prehistoric_journey/"+path));
        if(a!=null)player.getAdvancements().award(a,"done");
    }
    public static boolean ice(String id){
        return DinoRegistry.ENTRIES.stream().anyMatch(e->e.species().id().equals(id) && ice(e.species()));
    }
    public static boolean ice(com.dinoworldteam.dinoworld.data.Species s){
        return s.group().equals("CenozoicMammalAI")||s.group().equals("FlightlessBirdAI")||Set.of("great_auk","haasts_eagle","passenger_pigeon","basilosaurus","stellers_sea_cow").contains(s.id());
    }
}
