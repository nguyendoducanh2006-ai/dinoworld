package com.dinoworldteam.dinoworld.mixin;

import com.dinoworldteam.dinoworld.gameplay.FabricHooks;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(LivingEntity.class)
public abstract class LivingEntityHooksMixin {
    @Inject(method = "hurt", at = @At("HEAD"), cancellable = true)
    private void dinoworld$cancelHurt(DamageSource source, float amount, CallbackInfoReturnable<Boolean> cir) {
        LivingEntity self = (LivingEntity) (Object) this;
        if (FabricHooks.modifyIncomingDamage(self, source, amount) < 0f) {
            cir.setReturnValue(false);
        }
    }

    @ModifyVariable(method = "hurt", at = @At("HEAD"), argsOnly = true, ordinal = 0)
    private float dinoworld$modifyDamage(float amount, DamageSource source) {
        LivingEntity self = (LivingEntity) (Object) this;
        float modified = FabricHooks.modifyIncomingDamage(self, source, amount);
        return modified < 0f ? 0f : modified;
    }

    @ModifyVariable(method = "knockback", at = @At("HEAD"), argsOnly = true, ordinal = 0)
    private double dinoworld$modifyKnockback(double strength) {
        LivingEntity self = (LivingEntity) (Object) this;
        return FabricHooks.modifyKnockback(self, (float) strength);
    }

    @Inject(method = "dropAllDeathLoot", at = @At("TAIL"))
    private void dinoworld$extraDrops(net.minecraft.server.level.ServerLevel level, DamageSource source, CallbackInfo ci) {
        FabricHooks.addExtraDeathDrops((LivingEntity) (Object) this);
    }

    @Inject(method = "tick", at = @At("TAIL"))
    private void dinoworld$tickDinosaur(CallbackInfo ci) {
        if ((Object) this instanceof com.dinoworldteam.dinoworld.entity.Dinosaur dino) {
            com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.tickDinosaur(dino);
        }
    }
}
