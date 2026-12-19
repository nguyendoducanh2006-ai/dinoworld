package com.dinoworldteam.dinoworld.mixin.client;

import com.dinoworldteam.dinoworld.client.DinoGunClient;
import com.dinoworldteam.dinoworld.gameplay.TranqItem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ItemInHandRenderer.class)
public abstract class ItemInHandGunMixin {
    @Shadow
    public abstract void renderItem(net.minecraft.world.entity.LivingEntity entity, ItemStack stack,
                                    ItemDisplayContext context, boolean leftHand, PoseStack poseStack,
                                    MultiBufferSource buffer, int light);

    @Inject(method = "renderArmWithItem", at = @At("HEAD"), cancellable = true)
    private void dinoworld$renderTranqRifle(
            AbstractClientPlayer player,
            float partialTick,
            float pitch,
            InteractionHand hand,
            float swingProgress,
            ItemStack itemInHand,
            float equipProcess,
            PoseStack poseStack,
            MultiBufferSource buffer,
            int light,
            CallbackInfo ci) {
        if (!(itemInHand.getItem() instanceof TranqItem)) return;
        HumanoidArm arm = hand == InteractionHand.MAIN_HAND ? player.getMainArm() : player.getMainArm().getOpposite();
        boolean isRight = arm == HumanoidArm.RIGHT;

        poseStack.pushPose();
        if (isRight && DinoGunClient.isScopeVisible()) {
            poseStack.translate(0.0f, -4.0f, 0.0f);
        } else {
            int side = isRight ? 1 : -1;
            float recoil = isRight ? DinoGunClient.recoilProgress() : 0.0f;
            float reloadProg = TranqItem.getReloadProgress(itemInHand);
            float reloadDip = reloadProg > 0.0f ? (float) Math.sin(reloadProg * Math.PI) : 0.0f;
            poseStack.translate(
                    side * (0.44f - reloadDip * 0.10f),
                    -0.34f - equipProcess * 0.42f + recoil * 0.045f - reloadDip * 0.18f,
                    -0.76f + recoil * 0.16f + reloadDip * 0.08f
            );
            poseStack.mulPose(Axis.XP.rotationDegrees(recoil * 11.0f - reloadDip * 28.0f));
            poseStack.mulPose(Axis.YP.rotationDegrees(side * 2.5f + reloadDip * 22.0f));
            poseStack.mulPose(Axis.ZP.rotationDegrees(reloadDip * -18.0f));
        }
        ItemDisplayContext ctx = isRight ? ItemDisplayContext.FIRST_PERSON_RIGHT_HAND : ItemDisplayContext.FIRST_PERSON_LEFT_HAND;
        this.renderItem(player, itemInHand, ctx, !isRight, poseStack, buffer, light);
        poseStack.popPose();
        ci.cancel();
    }
}
