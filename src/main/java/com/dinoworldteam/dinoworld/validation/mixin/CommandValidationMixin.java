package com.dinoworldteam.dinoworld.validation.mixin;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.mojang.brigadier.AmbiguityConsumer;
import com.mojang.brigadier.CommandDispatcher;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import com.dinoworldteam.dinoworld.validation.TeleportValidation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** Loaded only by the Gradle client and GameTest launch arguments. */
@Mixin(Commands.class)
public abstract class CommandValidationMixin {
    @WrapOperation(method = "validate", at = @At(value = "INVOKE",
            target = "Lcom/mojang/brigadier/CommandDispatcher;findAmbiguities(Lcom/mojang/brigadier/AmbiguityConsumer;)V"))
    private static void dinoworld$validateCompletePaths(CommandDispatcher<CommandSourceStack> dispatcher,
            AmbiguityConsumer<CommandSourceStack> diagnostics, Operation<Void> original) {
        var validation = new TeleportValidation(dispatcher, diagnostics);
        original.call(dispatcher, validation);
        validation.report();
    }
}
