package com.dinoworldteam.dinoworld.gameplay;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.saveddata.maps.*;
import net.minecraft.network.chat.Component;
import com.dinoworldteam.dinoworld.DinoWorld;
public final class ExpeditionMap extends Item{
    public ExpeditionMap(){super(new Properties().stacksTo(1));}
    @Override public InteractionResultHolder<ItemStack> use(Level level,Player player,InteractionHand hand){
        var stack=player.getItemInHand(hand);
        if(level instanceof ServerLevel server){
            if(stack.is(Expansion.item("boss_locator_map"))){
                if(!level.dimension().location().getNamespace().equals(DinoWorld.ID)){
                    player.displayClientMessage(Component.translatable("msg.dinoworld.boss_map_era_only"),true);
                    return InteractionResultHolder.fail(stack);
                }
                BlockPos target=TimeTravel.nearestBossCenter(player.blockPosition());
                var map=MapItem.create(level,target.getX(),target.getZ(),(byte)3,true,true);
                MapItemSavedData.addTargetDecoration(map,target,"boss",MapDecorationTypes.RED_X);
                map.set(DataComponents.ITEM_NAME,Component.translatable("item.dinoworld.boss_locator_map"));
                player.displayClientMessage(Component.translatable("msg.dinoworld.boss_located",target.getX(),target.getZ()),true);
                return InteractionResultHolder.success(map);
            }
            var tag=TagKey.create(Registries.STRUCTURE,DinoWorld.id(level.dimension()==Level.END?"expedition_end":"expedition_ruins"));
            var target=server.findNearestMapStructure(tag,player.blockPosition(),64,false);
            if(target==null){player.displayClientMessage(Component.translatable("msg.dinoworld.no_site"),true);return InteractionResultHolder.fail(stack);}
            var map=MapItem.create(level,target.getX(),target.getZ(),(byte)2,true,true);
            MapItemSavedData.addTargetDecoration(map,target,"site",MapDecorationTypes.RED_X);
            return InteractionResultHolder.success(map);
        }
        return InteractionResultHolder.sidedSuccess(stack,true);
    }
}
