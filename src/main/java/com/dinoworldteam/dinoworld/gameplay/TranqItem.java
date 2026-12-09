package com.dinoworldteam.dinoworld.gameplay;

import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Snowball;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.level.Level;

public final class TranqItem extends Item {
    private static final String TAG_AMMO = "dw_ammo";
    private static final String TAG_RELOAD = "dw_reload";
    private final boolean apex;

    TranqItem(boolean apex) {
        super(new Properties().stacksTo(1));
        this.apex = apex;
    }

    public boolean isApex() {
        return apex;
    }

    public int maxAmmo() {
        return apex ? 4 : 6;
    }

    public int reloadTicks() {
        return apex ? 50 : 40;
    }

    public int fireCooldownTicks() {
        return apex ? 16 : 20;
    }

    public Item ammoItem() {
        return Expansion.item(apex ? "apex_tranq_dart" : "tranq_dart");
    }

    public static int getAmmo(ItemStack stack) {
        if (!(stack.getItem() instanceof TranqItem gun)) return 0;
        var tag = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
        return tag.contains(TAG_AMMO, Tag.TAG_INT) ? Math.clamp(tag.getInt(TAG_AMMO), 0, gun.maxAmmo()) : gun.maxAmmo();
    }

    public static void setAmmo(ItemStack stack, int ammo) {
        if (!(stack.getItem() instanceof TranqItem gun)) return;
        int clamped = Math.clamp(ammo, 0, gun.maxAmmo());
        CustomData.update(DataComponents.CUSTOM_DATA, stack, tag -> tag.putInt(TAG_AMMO, clamped));
    }

    public static int getReloadTicks(ItemStack stack) {
        var tag = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
        return tag.contains(TAG_RELOAD, Tag.TAG_INT) ? Math.max(0, tag.getInt(TAG_RELOAD)) : 0;
    }

    public static boolean isReloading(ItemStack stack) {
        return getReloadTicks(stack) > 0;
    }

    public static float getReloadProgress(ItemStack stack) {
        if (!(stack.getItem() instanceof TranqItem gun)) return 0.0f;
        int rem = getReloadTicks(stack);
        if (rem <= 0) return 0.0f;
        return 1.0f - Math.clamp((float) rem / gun.reloadTicks(), 0.0f, 1.0f);
    }

    public static int countSpareDarts(Player player, ItemStack gunStack) {
        if (!(gunStack.getItem() instanceof TranqItem gun)) return 0;
        Item ammo = gun.ammoItem();
        int total = 0;
        for (int i = 0; i < player.getInventory().getContainerSize(); i++) {
            ItemStack st = player.getInventory().getItem(i);
            if (st.is(ammo)) total += st.getCount();
        }
        return total;
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        // Right-click is handled on client for Scope / ADS toggle rather than firing.
        return InteractionResultHolder.pass(player.getItemInHand(hand));
    }

    public static boolean tryFire(Player player, InteractionHand hand, boolean aiming) {
        ItemStack held = player.getItemInHand(hand);
        if (!(held.getItem() instanceof TranqItem gun)) return false;
        if (isReloading(held) || player.getCooldowns().isOnCooldown(gun)) return false;
        int ammo = getAmmo(held);
        if (ammo <= 0) {
            if (!startReload(player, hand)) {
                player.level().playSound(null, player.getX(), player.getY(), player.getZ(),
                        SoundEvents.DISPENSER_FAIL, SoundSource.PLAYERS, 0.7f, 1.4f);
                player.displayClientMessage(Component.translatable("hud.dinoworld.out_of_ammo"), true);
            }
            return false;
        }
        Level level = player.level();
        var dart = new Snowball(level, player);
        dart.setItem(new ItemStack(gun.ammoItem()));
        dart.addTag(gun.apex ? "dw_apex_dart" : "dw_dart");
        float velocity = aiming ? (gun.apex ? 3.2f : 2.75f) : (gun.apex ? 2.5f : 2.3f);
        float inaccuracy = aiming ? 0.15f : 1.0f;
        dart.shootFromRotation(player, player.getXRot(), player.getYRot(), 0.0f, velocity, inaccuracy);
        level.addFreshEntity(dart);
        level.playSound(null, player.getX(), player.getY(), player.getZ(),
                gun.apex ? SoundEvents.CROSSBOW_SHOOT : SoundEvents.ARROW_SHOOT,
                SoundSource.PLAYERS, 0.9f, gun.apex ? 1.25f : 1.05f);
        setAmmo(held, ammo - 1);
        player.getCooldowns().addCooldown(gun, gun.fireCooldownTicks());
        return true;
    }

    public static boolean startReload(Player player, InteractionHand hand) {
        ItemStack held = player.getItemInHand(hand);
        if (!(held.getItem() instanceof TranqItem gun)) return false;
        if (isReloading(held)) return false;
        int ammo = getAmmo(held);
        if (ammo >= gun.maxAmmo()) return false;
        if (!player.isCreative() && countSpareDarts(player, held) <= 0) {
            player.level().playSound(null, player.getX(), player.getY(), player.getZ(),
                    SoundEvents.DISPENSER_FAIL, SoundSource.PLAYERS, 0.7f, 1.4f);
            player.displayClientMessage(Component.translatable("hud.dinoworld.out_of_ammo"), true);
            return false;
        }
        CustomData.update(DataComponents.CUSTOM_DATA, held, tag -> tag.putInt(TAG_RELOAD, gun.reloadTicks()));
        player.level().playSound(null, player.getX(), player.getY(), player.getZ(),
                SoundEvents.CROSSBOW_LOADING_START, SoundSource.PLAYERS, 0.85f, 1.1f);
        return true;
    }

    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slotId, boolean isSelected) {
        if (level.isClientSide || !(entity instanceof Player player)) return;
        int rem = getReloadTicks(stack);
        if (rem <= 0) return;
        boolean stillHeld = isSelected || player.getOffhandItem() == stack;
        if (!stillHeld) {
            CustomData.update(DataComponents.CUSTOM_DATA, stack, tag -> tag.remove(TAG_RELOAD));
            return;
        }
        if (rem > 1) {
            int next = rem - 1;
            CustomData.update(DataComponents.CUSTOM_DATA, stack, tag -> tag.putInt(TAG_RELOAD, next));
            return;
        }
        // Complete reload
        CustomData.update(DataComponents.CUSTOM_DATA, stack, tag -> tag.remove(TAG_RELOAD));
        int current = getAmmo(stack);
        int need = Math.max(0, maxAmmo() - current);
        int loaded;
        if (player.isCreative()) {
            loaded = need;
        } else {
            int avail = countSpareDarts(player, stack);
            loaded = Math.min(need, avail);
            if (loaded > 0) {
                Item ammo = ammoItem();
                player.getInventory().clearOrCountMatchingItems(s -> s.is(ammo), loaded, player.inventoryMenu.getCraftSlots());
            }
        }
        if (loaded > 0) {
            setAmmo(stack, current + loaded);
            level.playSound(null, player.getX(), player.getY(), player.getZ(),
                    SoundEvents.CROSSBOW_LOADING_END, SoundSource.PLAYERS, 0.9f, 1.05f);
        } else {
            level.playSound(null, player.getX(), player.getY(), player.getZ(),
                    SoundEvents.DISPENSER_FAIL, SoundSource.PLAYERS, 0.7f, 1.4f);
        }
    }

    @Override
    public boolean shouldCauseReequipAnimation(ItemStack oldStack, ItemStack newStack, boolean slotChanged) {
        return slotChanged || oldStack.getItem() != newStack.getItem();
    }

    @Override
    public boolean isBarVisible(ItemStack stack) {
        return isReloading(stack) || getAmmo(stack) < maxAmmo();
    }

    @Override
    public int getBarWidth(ItemStack stack) {
        if (isReloading(stack)) {
            return Math.round(13.0f * getReloadProgress(stack));
        }
        return Math.round(13.0f * getAmmo(stack) / (float) maxAmmo());
    }

    @Override
    public int getBarColor(ItemStack stack) {
        if (isReloading(stack)) return 0xFFF2A93B;
        int ammo = getAmmo(stack);
        return ammo > 1 ? (apex ? 0xFF56F2EC : 0xFF42E695) : 0xFFFF5E5E;
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("hud.dinoworld.ammo", getAmmo(stack), maxAmmo())
                .withStyle(ChatFormatting.AQUA));
        tooltip.add(Component.translatable("tooltip.dinoworld.gun_controls")
                .withStyle(ChatFormatting.GRAY));
    }
}

