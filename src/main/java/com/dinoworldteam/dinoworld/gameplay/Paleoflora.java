package com.dinoworldteam.dinoworld.gameplay;
import java.util.Optional;
import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.grower.TreeGrower;
import net.minecraft.world.level.block.state.BlockBehaviour;
public final class Paleoflora{
    static Block block(String name,String kind){
        return switch(kind){
            case "log"->new RotatedPillarBlock(BlockBehaviour.Properties.ofFullCopy(Blocks.SPRUCE_LOG));
            case "leaves"->new LeavesBlock(BlockBehaviour.Properties.ofFullCopy(Blocks.OAK_LEAVES));
            case "planks"->new Block(BlockBehaviour.Properties.ofFullCopy(Blocks.OAK_PLANKS));
            case "sapling"->new SaplingBlock(new TreeGrower("dinoworld:"+name,Optional.empty(),Optional.of(ResourceKey.create(Registries.CONFIGURED_FEATURE,DinoWorld.id(name.replace("_sapling","_tree")))),Optional.empty()),BlockBehaviour.Properties.ofFullCopy(Blocks.OAK_SAPLING));
            case "aquatic_plant"->new SeagrassBlock(BlockBehaviour.Properties.ofFullCopy(Blocks.SEAGRASS));
            case "plant"->{
                var props=BlockBehaviour.Properties.ofFullCopy(Blocks.FERN);
                if(name.equals("ancient_moss")||name.equals("fern_meadow"))props=props.offsetType(BlockBehaviour.OffsetType.NONE);
                yield new FlowerBlock(MobEffects.SATURATION,1,props);
            }
            default->new Block(BlockBehaviour.Properties.ofFullCopy(switch(name){case "ancient_glacier_ice"->Blocks.BLUE_ICE;case "volcanic_ash"->Blocks.GRAVEL;case "prehistoric_mud","permafrost_dirt"->Blocks.DIRT;default->Blocks.BASALT;}));
        };
    }
}
