package com.dinoworldteam.dinoworld.registry;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import java.util.function.Supplier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.*;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.context.UseOnContext;
public final class IncubationItem extends Item {
    private final Supplier<EntityType<Dinosaur>> type;
    IncubationItem(Supplier<EntityType<Dinosaur>> type){super(new Properties());this.type=type;}
    @Override public InteractionResult useOn(UseOnContext ctx){
        if(ctx.getPlayer()!=null)ctx.getPlayer().displayClientMessage(net.minecraft.network.chat.Component.translatable("msg.dinoworld.incubator_required"),true);
        return InteractionResult.FAIL;
    }
}
