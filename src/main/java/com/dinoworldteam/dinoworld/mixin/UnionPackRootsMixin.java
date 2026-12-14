package com.dinoworldteam.dinoworld.mixin;

import java.net.URISyntaxException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.function.Supplier;
import com.google.common.collect.ImmutableMap;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.VanillaPackResources;
import net.minecraft.server.packs.VanillaPackResourcesBuilder;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/** Resolve NeoForge union filesystem markers without converting or unpacking the archive. */
@Mixin(VanillaPackResourcesBuilder.class)
public abstract class UnionPackRootsMixin {
    @ModifyArg(method = "<clinit>", index = 0, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/Util;make(Ljava/util/function/Supplier;)Ljava/lang/Object;"))
    private static Supplier<Map<PackType, Path>> dinoworld$unionRoots(Supplier<Map<PackType, Path>> original) {
        synchronized (VanillaPackResources.class) {
            var roots = ImmutableMap.<PackType, Path>builder();
            try {
                for (PackType type : PackType.values()) {
                    var marker = VanillaPackResources.class.getResource("/" + type.getDirectory() + "/.mcassetsroot");
                    if (marker == null || !"union".equals(marker.getProtocol())) return original;
                    var path = Path.of(marker.toURI());
                    var root = path.getParent();
                    if (root == null || !Files.isRegularFile(path) || !Files.isDirectory(root)
                            || !type.getDirectory().equals(root.getFileName().toString())) return original;
                    roots.put(type, root);
                }
            } catch (URISyntaxException | RuntimeException unavailable) {
                // Keep vanilla resolution and its diagnostics for invalid or mixed roots.
                return original;
            }
            return roots::build;
        }
    }
}
