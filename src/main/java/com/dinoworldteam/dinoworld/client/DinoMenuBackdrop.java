package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.VertexSorting;
import java.lang.reflect.Field;
import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.LoadingOverlay;
import net.minecraft.client.gui.screens.Overlay;
import net.minecraft.client.gui.screens.ReceivingLevelScreen;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ScreenEvent;
import org.joml.Matrix4f;

@EventBusSubscriber(modid = DinoWorld.ID, value = Dist.CLIENT)
public final class DinoMenuBackdrop {
    private static final ResourceLocation BACKDROP_TEX = DinoWorld.id("textures/gui/title/dinoworld_backdrop.png");
    private static final ResourceLocation LOGO_TEX = DinoWorld.id("textures/gui/title/dinoworld_logo.png");
    private static final int TEX_W = 1920;
    private static final int TEX_H = 1080;

    private static final class DinoTitleScreen extends TitleScreen {
        @Override
        protected void renderPanorama(GuiGraphics g, float partialTick) {
            renderAnimatedBackdrop(g, this.width, this.height, 1.0f, false);
        }
    }

    private static final class DinoLoadingOverlay extends Overlay {
        private static final Field FIELD_CURRENT_PROGRESS = findField("currentProgress");
        private static final Field FIELD_FADE_OUT_START = findField("fadeOutStart");

        private final Minecraft mc;
        private final LoadingOverlay inner;
        private float smoothProgress = 0.05f;

        DinoLoadingOverlay(Minecraft mc, LoadingOverlay inner) {
            this.mc = mc;
            this.inner = inner;
        }

        private static Field findField(String name) {
            for (Class<?> c = innerClassChainStart(); c != null && c != Object.class; c = c.getSuperclass()) {
                try {
                    Field f = c.getDeclaredField(name);
                    f.setAccessible(true);
                    return f;
                } catch (NoSuchFieldException ignored) {
                }
            }
            return null;
        }

        private static Class<?> innerClassChainStart() {
            try {
                return Class.forName("net.neoforged.neoforge.client.loading.NeoForgeLoadingOverlay");
            } catch (ClassNotFoundException ignored) {
                return LoadingOverlay.class;
            }
        }

        @Override
        public boolean isPauseScreen() {
            return inner.isPauseScreen();
        }

        @Override
        public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
            Matrix4f savedProj = new Matrix4f(RenderSystem.getProjectionMatrix());
            VertexSorting savedSort = RenderSystem.getVertexSorting();
            Matrix4f savedMv = new Matrix4f(RenderSystem.getModelViewMatrix());
            g.flush();

            inner.render(g, mouseX, mouseY, partialTick);
            g.flush();

            RenderSystem.setProjectionMatrix(savedProj, savedSort);
            RenderSystem.getModelViewMatrix().set(savedMv);
            RenderSystem.applyModelViewMatrix();

            // inner.render finishes by calling mc.setOverlay(null) once fade-out completes
            if (mc.getOverlay() != this) {
                return;
            }

            float fadeAlpha = 1.0f;
            float targetProg = smoothProgress;
            try {
                if (FIELD_CURRENT_PROGRESS != null && FIELD_CURRENT_PROGRESS.getDeclaringClass().isInstance(inner)) {
                    targetProg = Mth.clamp(FIELD_CURRENT_PROGRESS.getFloat(inner), 0.0f, 1.0f);
                }
                if (FIELD_FADE_OUT_START != null && FIELD_FADE_OUT_START.getDeclaringClass().isInstance(inner)) {
                    long fos = FIELD_FADE_OUT_START.getLong(inner);
                    if (fos > -1L) {
                        float f = (float) (Util.getMillis() - fos) / 1000.0f;
                        fadeAlpha = 1.0f - Mth.clamp(f - 1.0f, 0.0f, 1.0f);
                    }
                }
            } catch (IllegalAccessException ignored) {
            }

            if (fadeAlpha <= 0.01f) {
                return;
            }
            smoothProgress = Mth.lerp(0.18f, smoothProgress, Math.max(smoothProgress, targetProg));

            int w = g.guiWidth();
            int h = g.guiHeight();
            renderAnimatedBackdrop(g, w, h, fadeAlpha, true);

            // Render pulsing official DinoWorld crest badge
            double t = Util.getMillis() / 1000.0;
            int logoSize = 96;
            int lx = w / 2 - logoSize / 2;
            int ly = Math.max(20, h / 2 - 86);
            int alphaByte = Mth.clamp((int) (fadeAlpha * 255.0f), 0, 255);

            // Brass pedestal frame behind crest
            int frameCol = (alphaByte << 24) | 0x201812;
            int borderCol = (alphaByte << 24) | 0xE2A63C;
            g.fill(lx - 4, ly - 4, lx + logoSize + 4, ly + logoSize + 4, borderCol);
            g.fill(lx - 2, ly - 2, lx + logoSize + 2, ly + logoSize + 2, frameCol);

            RenderSystem.enableBlend();
            RenderSystem.defaultBlendFunc();
            RenderSystem.setShaderColor(1.0f, 1.0f, 1.0f, fadeAlpha);
            g.blit(LOGO_TEX, lx, ly, logoSize, logoSize, 0.0f, 0.0f, 512, 512, 512, 512);
            RenderSystem.setShaderColor(1.0f, 1.0f, 1.0f, 1.0f);
            RenderSystem.disableBlend();

            // Sleek amber progress bar
            int barW = Math.min(260, w - 48);
            int bx = w / 2 - barW / 2;
            int by = ly + logoSize + 24;
            g.fill(bx - 1, by - 1, bx + barW + 1, by + 9, (alphaByte << 24) | 0xDFA842);
            g.fill(bx, by, bx + barW, by + 8, (alphaByte << 24) | 0x10141C);
            int fillW = Math.max(4, Math.round(barW * Mth.clamp(smoothProgress, 0.02f, 1.0f)));
            g.fill(bx + 1, by + 1, bx + fillW - 1, by + 7, (alphaByte << 24) | 0xF59F24);
            g.fill(bx + 1, by + 1, bx + fillW - 1, by + 3, (alphaByte << 24) | 0xFFE38A);

            String dots = ".".repeat(((int) (t * 2.5)) % 4);
            int pct = Math.round(Mth.clamp(smoothProgress, 0.0f, 1.0f) * 100.0f);
            String label = "DinoWorld — Loading " + pct + "%" + dots;
            g.drawCenteredString(mc.font, label, w / 2, by + 16, (alphaByte << 24) | 0xFCE7B2);
            g.flush();
        }
    }

    public static void wrapOverlayIfNeeded() {
        Minecraft mc = Minecraft.getInstance();
        if (mc != null && mc.getOverlay() instanceof LoadingOverlay lo) {
            mc.setOverlay(new DinoLoadingOverlay(mc, lo));
        }
    }

    @SubscribeEvent
    public static void onClientTick(ClientTickEvent.Pre event) {
        wrapOverlayIfNeeded();
    }

    @SubscribeEvent
    public static void onScreenOpen(ScreenEvent.Opening event) {
        if (event.getNewScreen() != null && event.getNewScreen().getClass() == TitleScreen.class) {
            event.setNewScreen(new DinoTitleScreen());
        }
    }

    @SubscribeEvent
    public static void onBackgroundRendered(ScreenEvent.BackgroundRendered event) {
        Minecraft mc = Minecraft.getInstance();
        Screen screen = event.getScreen();
        if (mc.level == null && !(screen instanceof TitleScreen)) {
            renderAnimatedBackdrop(event.getGuiGraphics(), screen.width, screen.height, 1.0f, true);
        }
    }

    @SubscribeEvent
    public static void onScreenRenderPre(ScreenEvent.Render.Pre event) {
        wrapOverlayIfNeeded();
        if (event.getScreen() instanceof ReceivingLevelScreen screen) {
            event.setCanceled(true);
            GuiGraphics g = event.getGuiGraphics();
            Minecraft mc = Minecraft.getInstance();
            renderAnimatedBackdrop(g, screen.width, screen.height, 1.0f, true);
            String dots = ".".repeat(((int) (Util.getMillis() / 350L)) % 4);
            Component title = Component.translatable("multiplayer.downloadingTerrain");
            g.drawCenteredString(mc.font, title.getString() + dots, screen.width / 2, screen.height / 2 - 8, 0xFFFFF4D6);
        }
    }

    /**
     * Renders a live 60-FPS Ken Burns panning DinoWorld valley scene with rising volcano embers,
     * gliding pteranodons, and drifting prehistoric valley mist.
     */
    public static void renderAnimatedBackdrop(GuiGraphics g, int width, int height, float alpha, boolean darkenForReading) {
        if (width <= 0 || height <= 0 || alpha <= 0.01f) {
            return;
        }
        double t = Util.getMillis() / 1000.0;

        // 1. Cover-fit 1920x1080 texture with smooth Ken Burns zoom (1.06x -> 1.13x) & gentle horizontal/vertical drift
        float baseScale = Math.max((float) width / TEX_W, (float) height / TEX_H);
        float zoom = 1.095f + 0.035f * (float) Math.sin(t * 0.14);
        float drawW = TEX_W * baseScale * zoom;
        float drawH = TEX_H * baseScale * zoom;
        float maxSlackX = Math.max(0.0f, drawW - width);
        float maxSlackY = Math.max(0.0f, drawH - height);
        float panX = -0.5f * maxSlackX + 0.36f * maxSlackX * (float) Math.sin(t * 0.11);
        float panY = -0.5f * maxSlackY + 0.28f * maxSlackY * (float) Math.cos(t * 0.09);

        var pose = g.pose();
        pose.pushPose();
        pose.translate(panX, panY, 0.0f);
        pose.scale(baseScale * zoom, baseScale * zoom, 1.0f);

        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();
        RenderSystem.setShaderColor(1.0f, 1.0f, 1.0f, Mth.clamp(alpha, 0.0f, 1.0f));
        g.blit(BACKDROP_TEX, 0, 0, TEX_W, TEX_H, 0.0f, 0.0f, TEX_W, TEX_H, TEX_W, TEX_H);
        RenderSystem.setShaderColor(1.0f, 1.0f, 1.0f, 1.0f);
        pose.popPose();

        // 2. Drifting prehistoric valley mist ribbons
        for (int m = 0; m < 4; m++) {
            float speed = 9.0f + m * 4.5f;
            int mw = Math.max(120, width / 3);
            int mx = (int) (((t * speed + m * 210.0) % (width + mw)) - mw);
            int my = (int) (height * (0.48 + m * 0.075) + Math.sin(t * 0.6 + m) * 6.0);
            int ma = Math.round(alpha * (14 - m * 2));
            if (ma > 0) {
                g.fill(mx, my, mx + mw, my + 12, (ma << 24) | 0xFFE2B8);
            }
        }

        // 3. Gliding Pterosaur silhouettes in the upper sunset sky
        for (int p = 0; p < 5; p++) {
            double cycle = (t * (0.045 + p * 0.008) + p * 0.21) % 1.24 - 0.12;
            int px = (int) (cycle * width);
            int py = (int) (height * (0.11 + (p % 3) * 0.055) + Math.sin(t * 1.1 + p * 1.7) * 5.0);
            int flap = (int) Math.round(Math.sin(t * (5.2 + p * 0.7) + p) * 2.2);
            int pa = Math.round(alpha * (150 - p * 16));
            int col = (pa << 24) | 0x261B1A;
            if (pa > 0) {
                g.fill(px - 2, py, px + 3, py + 1, col);
                g.fill(px - 7, py - flap - 1, px - 2, py, col);
                g.fill(px + 3, py - flap - 1, px + 8, py, col);
                g.fill(px + 3, py, px + 5, py + 1, col);
            }
        }

        // 4. Rising glowing volcanic embers & golden jungle fireflies (48 particles)
        for (int i = 0; i < 48; i++) {
            boolean volcanoEmber = i < 22;
            double phase = (i * 0.173) % 1.0;
            double speed = volcanoEmber ? 0.085 + (i % 5) * 0.015 : 0.045 + (i % 4) * 0.012;
            double prog = (t * speed + phase) % 1.0;
            double xNorm = volcanoEmber
                    ? 0.10 + ((i * 37) % 100) * 0.0024 + Math.sin(t * 1.4 + i) * 0.018
                    : ((i * 73) % 100) * 0.01 + Math.sin(t * 0.9 + i * 1.3) * 0.025;
            double yNorm = volcanoEmber
                    ? 0.56 - prog * 0.52
                    : 0.96 - prog * 0.65;
            int ex = (int) (xNorm * width);
            int ey = (int) (yNorm * height);
            float pulse = (float) (0.45 + 0.55 * Math.sin(t * 3.1 + i * 2.0));
            float edgeFade = (float) Math.sin(prog * Math.PI);
            int ea = Mth.clamp(Math.round(alpha * pulse * edgeFade * (volcanoEmber ? 210.0f : 165.0f)), 0, 255);
            if (ea > 6) {
                int coreCol = (ea << 24) | (volcanoEmber ? 0xFF9C2E : 0xFFE97D);
                int haloCol = ((ea / 3) << 24) | (volcanoEmber ? 0xFF4F18 : 0xFFC43D);
                g.fill(ex - 1, ey - 1, ex + 2, ey + 2, haloCol);
                g.fill(ex, ey, ex + 1, ey + 1, coreCol);
            }
        }

        // 5. Soft reading contrast scrim for menus / loading text + subtle warm cinematic border
        int scrimAlpha = Math.round(alpha * (darkenForReading ? 96.0f : 28.0f));
        if (scrimAlpha > 0) {
            g.fill(0, 0, width, height, (scrimAlpha << 24) | 0x0B0E14);
        }
        int barAlpha = Math.round(alpha * 55.0f);
        g.fillGradient(0, 0, width, Math.max(18, height / 9), (barAlpha << 24) | 0x090C12, 0x00090C12);
        g.fillGradient(0, height - Math.max(20, height / 8), width, height, 0x00090C12, (barAlpha << 24) | 0x090C12);
        RenderSystem.disableBlend();
    }
}
