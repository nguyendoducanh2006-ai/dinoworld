package com.dinoworldteam.dinoworld.client;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.SculkSovereignBoss;
import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.pipeline.TextureTarget;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import it.unimi.dsi.fastutil.floats.FloatArrayList;
import it.unimi.dsi.fastutil.ints.IntArrayList;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemDisplayContext;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.rendering.v1.CoreShaderRegistrationCallback;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.fabricmc.fabric.api.renderer.v1.model.ForwardingBakedModel;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.core.Direction;
import org.joml.Matrix4f;
import org.lwjgl.opengl.GL11;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;
import software.bernie.geckolib.util.RenderUtil;

/** Scene and hand use different projection matrices. Collect only the luminous
 * geometry in each pass and composite its blurred mask before drawing the HUD. */
public final class SovereignBloom {
    private static final int AMBER = 0xffff730b;
    private static final int ICE = 0xff42cfff;
    private static final int ECHO = 0xff04faff;
    private static final FloatArrayList positions = new FloatArrayList();
    private static final IntArrayList colours = new IntArrayList();
    private static final Matrix4f projection = new Matrix4f();
    private static ShaderInstance shader;
    private static RenderTarget mask, scratch;
    private static boolean world, hand;

    private SovereignBloom() {}

    public static void register() {
        CoreShaderRegistrationCallback.EVENT.register(ctx ->
                ctx.register(DinoWorld.id("sovereign_bloom"), DefaultVertexFormat.POSITION_COLOR, s -> shader = s));
        WorldRenderEvents.START.register(ctx -> begin());
        WorldRenderEvents.END.register(ctx -> finishWorld());
        HudRenderCallback.EVENT.register((graphics, delta) -> finishHand());
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> logout());
        ModelLoadingPlugin.register(pluginCtx -> pluginCtx.modifyModelAfterBake().register((model, context) -> {
            ModelResourceLocation top = context.topLevelId();
            if (top != null && top.id().getNamespace().equals(DinoWorld.ID) && "inventory".equals(top.variant())) {
                String path = top.id().getPath();
                if ("scarab_greatsword".equals(path) || "abyssal_echo_greatsword".equals(path)) {
                    return new Blade(model, path.startsWith("scarab"));
                }
            }
            return model;
        }));
    }

    private static void reset() {
        positions.clear();
        colours.clear();
    }

    private static void begin() {
        reset();
        world = Minecraft.getInstance().level != null;
        hand = false;
    }

    private static void finishWorld() {
        world = false;
        composite(true);
        hand = true;
    }

    private static void finishHand() {
        if (!hand) return;
        hand = false;
        composite(false);
    }

    private static void logout() {
        world = hand = false;
        reset();
        if (mask != null) {
            mask.destroyBuffers();
            scratch.destroyBuffers();
            mask = scratch = null;
        }
    }

    private static void vertex(Matrix4f view, float x, float y, float z, int colour) {
        if (colours.isEmpty()) projection.set(RenderSystem.getProjectionMatrix());
        positions.add(view.m00()*x + view.m10()*y + view.m20()*z + view.m30());
        positions.add(view.m01()*x + view.m11()*y + view.m21()*z + view.m31());
        positions.add(view.m02()*x + view.m12()*y + view.m22()*z + view.m32());
        colours.add(colour);
    }

    // The model has already transformed these vertices, including head rotation.
    static VertexConsumer inlay(VertexConsumer delegate, boolean scarab, boolean eyes, Matrix4f toBody) {
        if (!world) return delegate;
        Matrix4f view = new Matrix4f(RenderSystem.getModelViewMatrix());
        return new VertexConsumer() {
            @Override
            public VertexConsumer addVertex(float x, float y, float z) {
                int colour = ECHO;
                if (scarab) {
                    float localX = toBody.m00()*x + toBody.m10()*y + toBody.m20()*z + toBody.m30();
                    colour = eyes || localX < 0 ? AMBER : ICE;
                }
                vertex(view, x, y, z, colour);
                return delegate.addVertex(x, y, z);
            }
            @Override public VertexConsumer setColor(int r, int g, int b, int a) { return delegate.setColor(r, g, b, a); }
            @Override public VertexConsumer setUv(float u, float v) { return delegate.setUv(u, v); }
            @Override public VertexConsumer setUv1(int u, int v) { return delegate.setUv1(u, v); }
            @Override public VertexConsumer setUv2(int u, int v) { return delegate.setUv2(u, v); }
            @Override public VertexConsumer setNormal(float x, float y, float z) { return delegate.setNormal(x, y, z); }
        };
    }

    static final class CoreLayer extends GeoRenderLayer<SculkSovereignBoss> {
        CoreLayer(GeoRenderer<SculkSovereignBoss> renderer) { super(renderer); }

        @Override
        public void renderForBone(PoseStack pose, SculkSovereignBoss boss, GeoBone bone, RenderType type,
                                  MultiBufferSource buffers, VertexConsumer buffer, float tick, int light, int overlay) {
            if (!world || !"echo_core".equals(bone.getName()) || boss.isInvisible()) return;
            int colour = boss.isCoreExposed() ? 0xff20ffff : 0xff008b95;
            for (var cube : bone.getCubes()) {
                pose.pushPose();
                RenderUtil.translateToPivotPoint(pose, cube);
                RenderUtil.rotateMatrixAroundCube(pose, cube);
                RenderUtil.translateAwayFromPivotPoint(pose, cube);
                Matrix4f view = new Matrix4f(RenderSystem.getModelViewMatrix()).mul(pose.last().pose());
                for (var quad : cube.quads()) {
                    if (quad == null) continue;
                    for (var point : quad.vertices()) {
                        var p = point.position();
                        vertex(view, p.x, p.y, p.z, colour);
                    }
                }
                pose.popPose();
            }
        }
    }

    private record Source(int[] vertices, int colour) {}

    private static final class Blade extends ForwardingBakedModel {
        private final List<Source> sources = new ArrayList<>();

        Blade(BakedModel original, boolean scarab) {
            this.wrapped = original;
            if (original != null) {
                for (BakedQuad quad : original.getQuads(null, null, RandomSource.create(0))) {
                    int[] data = quad.getVertices();
                    if (data.length != 32 || (data[6] & 255) != 240) continue;
                    float x = 0, y = 0;
                    for (int i = 0; i < data.length; i += 8) {
                        x += Float.intBitsToFloat(data[i]);
                        y += Float.intBitsToFloat(data[i+1]);
                    }
                    if (y/4 < 5.5f/16) continue;
                    sources.add(new Source(data, scarab ? (x/4 > .5f ? AMBER : ICE) : ECHO));
                }
            }
        }

        public void captureTransform(ItemDisplayContext context, PoseStack pose) {
            boolean held = context == ItemDisplayContext.THIRD_PERSON_LEFT_HAND
                    || context == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND;
            if ((held && world) || (hand && context.firstPerson())) {
                Matrix4f view = new Matrix4f(RenderSystem.getModelViewMatrix()).mul(pose.last().pose())
                        .translate(-.5f, -.5f, -.5f);
                for (Source source : sources) {
                    int[] v = source.vertices;
                    for (int i = 0; i < v.length; i += 8)
                        vertex(view, Float.intBitsToFloat(v[i]), Float.intBitsToFloat(v[i+1]),
                                Float.intBitsToFloat(v[i+2]), source.colour);
                }
            }
        }
    }

    private static RenderTarget target(int width, int height) {
        RenderTarget result = new TextureTarget(width, height, false, Minecraft.ON_OSX);
        result.setClearColor(0, 0, 0, 0);
        result.setFilterMode(GL11.GL_LINEAR);
        return result;
    }

    private static void fullscreen(int texture, float pass) {
        shader.safeGetUniform("Pass").set(pass);
        RenderSystem.setShaderTexture(0, texture);
        BufferBuilder b = Tesselator.getInstance().begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_COLOR);
        b.addVertex(-1,-1,0).setColor(-1);
        b.addVertex(1,-1,0).setColor(-1);
        b.addVertex(1,1,0).setColor(-1);
        b.addVertex(-1,1,0).setColor(-1);
        BufferUploader.drawWithShader(b.buildOrThrow());
    }

    private static void composite(boolean depthTest) {
        if (shader == null || colours.isEmpty()) {
            reset();
            return;
        }
        RenderTarget main = Minecraft.getInstance().getMainRenderTarget();
        int w = Math.max(1, main.viewWidth/2), h = Math.max(1, main.viewHeight/2);
        ShaderInstance previous = RenderSystem.getShader();
        int texture = RenderSystem.getShaderTexture(0);
        try {
            if (mask == null || mask.width != w || mask.height != h) {
                if (mask != null) {
                    mask.destroyBuffers();
                    scratch.destroyBuffers();
                }
                mask = target(w,h);
                scratch = target(w,h);
            }
            mask.clear(Minecraft.ON_OSX);
            mask.bindWrite(true);
            RenderSystem.disableBlend();
            RenderSystem.disableCull();
            RenderSystem.disableDepthTest();
            RenderSystem.depthMask(false);
            RenderSystem.setShader(() -> shader);
            RenderSystem.setShaderTexture(0, main.getDepthTextureId());
            shader.safeGetUniform("SourceProjection").set(projection);
            shader.safeGetUniform("Pass").set(depthTest ? 0f : 1f);
            shader.safeGetUniform("MaskSize").set((float)w,(float)h);
            BufferBuilder b = Tesselator.getInstance().begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_COLOR);
            for (int i = 0; i < colours.size(); i++) {
                b.addVertex(positions.getFloat(3*i), positions.getFloat(3*i+1), positions.getFloat(3*i+2))
                        .setColor(colours.getInt(i));
            }
            BufferUploader.drawWithShader(b.buildOrThrow());
            scratch.bindWrite(true);
            fullscreen(mask.getColorTextureId(), 2);
            main.bindWrite(true);
            RenderSystem.enableBlend();
            RenderSystem.blendFuncSeparate(GL11.GL_ONE, GL11.GL_ONE, GL11.GL_ZERO, GL11.GL_ONE);
            fullscreen(scratch.getColorTextureId(), depthTest ? 3 : 4);
        } finally {
            reset();
            main.bindWrite(true);
            RenderSystem.setShaderTexture(0, texture);
            RenderSystem.setShader(() -> previous);
            RenderSystem.defaultBlendFunc();
            RenderSystem.disableBlend();
            RenderSystem.enableCull();
            RenderSystem.depthMask(true);
            RenderSystem.enableDepthTest();
        }
    }
}
