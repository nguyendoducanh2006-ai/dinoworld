package com.dinoworldteam.dinoworld.gameplay;
import net.minecraft.world.*;
import net.minecraft.world.item.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Snowball;
import net.minecraft.world.level.Level;
public final class TranqItem extends Item{
    private final boolean apex;
    TranqItem(boolean apex){super(new Properties().stacksTo(1));this.apex=apex;}
    @Override public InteractionResultHolder<ItemStack> use(Level level,Player p,InteractionHand hand){
        var held=p.getItemInHand(hand);var ammo=Expansion.item(apex?"apex_tranq_dart":"tranq_dart");
        if(!p.isCreative() && !p.getInventory().contains(new ItemStack(ammo)))return InteractionResultHolder.fail(held);
        if(!level.isClientSide){
            var dart=new Snowball(level,p);dart.setItem(new ItemStack(ammo));dart.addTag(apex?"dw_apex_dart":"dw_dart");dart.shootFromRotation(p,p.getXRot(),p.getYRot(),0,2.3f,1);
            level.addFreshEntity(dart);if(!p.isCreative())p.getInventory().clearOrCountMatchingItems(s->s.is(ammo),1,p.inventoryMenu.getCraftSlots());
            p.getCooldowns().addCooldown(this,apex?24:32);
        }
        return InteractionResultHolder.sidedSuccess(held,level.isClientSide);
    }
}
