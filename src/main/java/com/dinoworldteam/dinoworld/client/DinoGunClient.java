package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.GunNetwork;
import com.dinoworldteam.dinoworld.gameplay.GunNetwork.GunActionPayload;
import com.dinoworldteam.dinoworld.gameplay.TranqItem;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.Util;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ComputeFovModifierEvent;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import org.lwjgl.glfw.GLFW;

@EventBusSubscriber(modid = DinoWorld.ID, value = Dist.CLIENT)
public final class DinoGunClient {
    public static final KeyMapping RELOAD_KEY = new KeyMapping(
            "key.dinoworld.reload",
            InputConstants.Type.KEYSYM,
            GLFW.GLFW_KEY_R,
            "key.categories.dinoworld"
    );
    public static final KeyMapping MOUNT_ATTACK_KEY = new KeyMapping(
            "key.dinoworld.mount_attack",
            InputConstants.Type.KEYSYM,
            GLFW.GLFW_KEY_G,
            "key.categories.dinoworld"
    );
    public static final KeyMapping MOUNT_ROAR_KEY = new KeyMapping(
            "key.dinoworld.mount_roar",
            InputConstants.Type.KEYSYM,
            GLFW.GLFW_KEY_V,
            "key.categories.dinoworld"
    );

    private static boolean aiming;
    private static float aimBlend;
    private static long lastFireMs;
    private static long lastScopeToggleMs;

    public static boolean isAiming() {
        return aiming;
    }

    public static boolean isScopeVisible() {
        Minecraft mc = Minecraft.getInstance();
        return aimBlend > 0.55f
                && mc != null
                && mc.player != null
                && mc.screen == null
                && mc.options.getCameraType().isFirstPerson()
                && mc.player.getMainHandItem().getItem() instanceof TranqItem;
    }

    public static float recoilProgress() {
        long elapsed = Util.getMillis() - lastFireMs;
        if (lastFireMs <= 0L || elapsed < 0L || elapsed > 220L) return 0.0f;
        float t = elapsed / 220.0f;
        return (float) Math.sin((1.0f - t) * Math.PI * 0.5);
    }

    @SubscribeEvent
    public static void onInteractionInput(InputEvent.InteractionKeyMappingTriggered event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.screen != null) return;
        ItemStack main = mc.player.getMainHandItem();
        if (!(main.getItem() instanceof TranqItem gun)) return;

        if (event.isAttack()) {
            event.setCanceled(true);
            event.setSwingHand(false);
            if (!TranqItem.isReloading(main) && !mc.player.getCooldowns().isOnCooldown(gun) && TranqItem.getAmmo(main) > 0) {
                lastFireMs = Util.getMillis();
            }
            PacketDistributor.sendToServer(new GunActionPayload(GunNetwork.ACTION_FIRE, aiming));
        } else if (event.isUseItem() && event.getHand() == InteractionHand.MAIN_HAND) {
            event.setCanceled(true);
            event.setSwingHand(false);
            long now = Util.getMillis();
            if (now - lastScopeToggleMs < 220L) return;
            lastScopeToggleMs = now;
            if (TranqItem.isReloading(main)) {
                aiming = false;
                return;
            }
            aiming = !aiming;
            mc.player.playSound(aiming ? SoundEvents.SPYGLASS_USE : SoundEvents.SPYGLASS_STOP_USING, 0.7f, 1.1f);
        }
    }

    @SubscribeEvent
    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.screen != null) {
            aiming = false;
            aimBlend = 0.0f;
            return;
        }
        ItemStack main = mc.player.getMainHandItem();
        boolean holdingGun = main.getItem() instanceof TranqItem;
        if (!holdingGun || TranqItem.isReloading(main)) {
            aiming = false;
        }

        while (RELOAD_KEY.consumeClick()) {
            if (holdingGun) {
                aiming = false;
                PacketDistributor.sendToServer(new GunActionPayload(GunNetwork.ACTION_RELOAD, false));
            }
        }
        boolean ridingDino = mc.player.getVehicle() instanceof com.dinoworldteam.dinoworld.entity.Dinosaur;
        while (MOUNT_ATTACK_KEY.consumeClick()) {
            if (ridingDino) {
                PacketDistributor.sendToServer(new GunActionPayload(GunNetwork.ACTION_MOUNT_ATTACK, false));
            }
        }
        while (MOUNT_ROAR_KEY.consumeClick()) {
            if (ridingDino) {
                PacketDistributor.sendToServer(new GunActionPayload(GunNetwork.ACTION_MOUNT_ROAR, false));
            }
        }

        float target = aiming ? 1.0f : 0.0f;
        aimBlend = Mth.clamp(aimBlend + Math.signum(target - aimBlend) * Math.min(0.28f, Math.abs(target - aimBlend)), 0.0f, 1.0f);
    }

    @SubscribeEvent
    public static void onComputeFov(ComputeFovModifierEvent event) {
        Minecraft mc = Minecraft.getInstance();
        if (aimBlend <= 0.01f || mc.player == null) return;
        if (mc.player.getMainHandItem().getItem() instanceof TranqItem gun) {
            float zoomTarget = gun.isApex() ? 0.34f : 0.52f;
            event.setNewFovModifier(Mth.lerp(aimBlend, event.getNewFovModifier(), zoomTarget));
        }
    }

    public static void renderHud(GuiGraphics g, DeltaTracker deltaTracker) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.screen != null) return;
        if (mc.player.getVehicle() instanceof com.dinoworldteam.dinoworld.entity.Dinosaur mount) {
            renderMountHud(g, mc, mount);
        }
        ItemStack main = mc.player.getMainHandItem();
        if (!(main.getItem() instanceof TranqItem gun)) return;

        int w = g.guiWidth();
        int h = g.guiHeight();

        // 1. Optical Scope Overlay (First-person ADS)
        if (isScopeVisible()) {
            renderScopeOverlay(g, mc, w, h, gun.isApex());
        }

        // 2. Compact Bottom-Right Tactical Ammo & Reload HUD
        int ammo = TranqItem.getAmmo(main);
        int maxAmmo = gun.maxAmmo();
        int spare = mc.player.isCreative() ? 999 : TranqItem.countSpareDarts(mc.player, main);
        boolean reloading = TranqItem.isReloading(main);
        float relProg = TranqItem.getReloadProgress(main);

        int boxW = 128;
        int boxH = 34;
        int bx = w - boxW - 10;
        int by = h - boxH - 10;
        int accent = gun.isApex() ? 0xFF39E6E2 : 0xFF3BE08D;

        g.fill(bx, by, bx + boxW, by + boxH, 0xB80E131B);
        g.fill(bx, by, bx + boxW, by + 1, accent);
        g.fill(bx, by + boxH - 1, bx + boxW, by + boxH, 0xFF283445);

        String spareStr = mc.player.isCreative() ? "∞" : Integer.toString(spare);
        String ammoLine = ammo + " / " + maxAmmo + "   (" + spareStr + ")";
        int ammoCol = ammo > 1 ? 0xFFFFFFFF : (ammo == 1 ? 0xFFFFC95C : 0xFFFF6666);
        g.drawString(mc.font, ammoLine, bx + 8, by + 6, ammoCol, true);

        if (reloading) {
            int barW = boxW - 16;
            g.fill(bx + 8, by + 20, bx + 8 + barW, by + 27, 0xFF1D2430);
            int filled = Math.max(2, Math.round(barW * relProg));
            g.fill(bx + 8, by + 20, bx + 8 + filled, by + 27, 0xFFF59E28);
            g.drawString(mc.font, Component.translatable("hud.dinoworld.reloading").getString(), bx + 10, by + 19, 0xFFFFE59E, true);
        } else {
            String keyName = RELOAD_KEY.getTranslatedKeyMessage().getString();
            String hint = "[" + keyName + "] Reload · LMB Shoot · RMB Scope";
            var pose = g.pose();
            pose.pushPose();
            pose.scale(0.68f, 0.68f, 1.0f);
            g.drawString(mc.font, hint, Math.round((bx + 8) / 0.68f), Math.round((by + 21) / 0.68f), 0xFFB0C4D8, false);
            pose.popPose();
        }
    }

    private static void renderMountHud(GuiGraphics g, Minecraft mc, com.dinoworldteam.dinoworld.entity.Dinosaur mount) {
        String atkKey = MOUNT_ATTACK_KEY.getTranslatedKeyMessage().getString();
        String roarKey = MOUNT_ROAR_KEY.getTranslatedKeyMessage().getString();
        String line = Component.translatable("hud.dinoworld.mount_controls", atkKey, roarKey).getString();
        int textW = mc.font.width(line);
        int boxW = textW + 14;
        int boxH = 18;
        int bx = 10;
        int by = g.guiHeight() - boxH - 10;
        g.fill(bx, by, bx + boxW, by + boxH, 0xB80E131B);
        g.fill(bx, by, bx + boxW, by + 1, 0xFFE8A438);
        g.fill(bx, by + boxH - 1, bx + boxW, by + boxH, 0xFF283445);
        g.drawString(mc.font, line, bx + 7, by + 5, 0xFFF2E8D0, true);
    }

    private static void renderScopeOverlay(GuiGraphics g, Minecraft mc, int w, int h, boolean apex) {
        int cx = w / 2;
        int cy = h / 2;
        int radius = Math.max(54, Math.round(Math.min(w, h) * 0.42f));
        int maskCol = 0xEE05070B;

        // Horizontal scanlines mask around the circular lens aperture
        for (int y = 0; y < h; y++) {
            int dy = y - cy;
            if (Math.abs(dy) >= radius) {
                g.fill(0, y, w, y + 1, maskCol);
            } else {
                int halfChord = (int) Math.sqrt((double) radius * radius - (double) dy * dy);
                int lx = cx - halfChord;
                int rx = cx + halfChord;
                if (lx > 0) g.fill(0, y, lx, y + 1, maskCol);
                if (rx < w) g.fill(rx, y, w, y + 1, maskCol);
                // Crisp outer lens ring (3px)
                g.fill(Math.max(0, lx - 2), y, lx + 1, y + 1, apex ? 0xFF7B3CE8 : 0xFF1E9E89);
                g.fill(rx - 1, y, Math.min(w, rx + 2), y + 1, apex ? 0xFF7B3CE8 : 0xFF1E9E89);
            }
        }

        // Subtle illuminated lens tint & crosshairs
        int hairCol = apex ? 0xCC6FFFE8 : 0xCC9EFFB8;
        int dimCol = 0xAA101820;
        g.fill(cx - radius + 4, cy, cx - 8, cy + 1, dimCol);
        g.fill(cx + 9, cy, cx + radius - 4, cy + 1, dimCol);
        g.fill(cx, cy - radius + 4, cx + 1, cy - 8, dimCol);
        g.fill(cx, cy + 9, cx + 1, cy + radius - 4, dimCol);

        g.fill(cx - 24, cy, cx - 7, cy + 1, hairCol);
        g.fill(cx + 8, cy, cx + 25, cy + 1, hairCol);
        g.fill(cx, cy - 24, cx + 1, cy - 7, hairCol);
        g.fill(cx, cy + 8, cx + 1, cy + 25, hairCol);

        // Mil-dots
        for (int step : new int[]{14, 28, 42}) {
            g.fill(cx - 2, cy + step, cx + 3, cy + step + 1, hairCol);
            g.fill(cx - step, cy - 1, cx - step + 1, cy + 2, hairCol);
            g.fill(cx + step, cy - 1, cx + step + 1, cy + 2, hairCol);
        }
        // Center illuminated reticle dot
        g.fill(cx - 1, cy - 1, cx + 2, cy + 2, apex ? 0xFFFF4DF0 : 0xFFFF4A4A);

        String mag = apex ? "3.5x ECHO SCOPE" : "2.0x TRANQ OPTIC";
        g.drawCenteredString(mc.font, mag, cx, cy + radius - 14, apex ? 0xFF88FFF8 : 0xFF9EFFCA);
    }
}
