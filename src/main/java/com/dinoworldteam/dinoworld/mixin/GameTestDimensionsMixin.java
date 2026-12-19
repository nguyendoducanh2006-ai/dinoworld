package com.dinoworldteam.dinoworld.mixin;

import net.minecraft.core.Registry;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestServer;
import net.minecraft.server.WorldLoader;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.dimension.LevelStem;
import net.minecraft.world.level.levelgen.WorldDimensions;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/** Vanilla GameTestServer bakes the flat preset against an empty LEVEL_STEM registry. */
@Mixin(GameTestServer.class)
public abstract class GameTestDimensionsMixin {
    @Redirect(
            method = "method_40377",
            at = @At(
                    value = "INVOKE",
                    target = "Lnet/minecraft/world/level/levelgen/WorldDimensions;bake(Lnet/minecraft/core/Registry;)Lnet/minecraft/world/level/levelgen/WorldDimensions$Complete;"
            )
    )
    private static WorldDimensions.Complete dinoworld$bakeWithCustomDimensions(
            WorldDimensions dimensions,
            Registry<LevelStem> emptyRegistry,
            LevelSettings settings,
            WorldLoader.DataLoadContext context) {
        return dimensions.bake(context.datapackDimensions().registryOrThrow(Registries.LEVEL_STEM));
    }
}
