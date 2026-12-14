package survivalcheck;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.EndgameBossGear;
import com.dinoworldteam.dinoworld.gameplay.Expansion;
import com.dinoworldteam.dinoworld.gameplay.TimeTravel;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.Entity;
import net.neoforged.neoforge.client.extensions.common.IClientItemExtensions;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import static survivalcheck.SurvivalProbe.check;

/** Opt-in checks against the running client resource manager, outside the release JAR. */
final class RenderChecks {
    static void verify(Minecraft mc) {
        var random = net.minecraft.util.RandomSource.create(917324L);
        for (String event : List.of("item.goat_horn.play", "entity.goat.screaming.horn_break")) {
            var id = net.minecraft.resources.ResourceLocation.withDefaultNamespace(event);
            var sounds = mc.getSoundManager().getSoundEvent(id);
            check(sounds != null && sounds.getWeight() > 0, "No playable sound for " + event);
            for (int i = 0; i < 32; i++) {
                var sound = sounds.getSound(random);
                check(sound != net.minecraft.client.sounds.SoundManager.EMPTY_SOUND
                        && mc.getResourceManager().getResource(sound.getPath()).isPresent(), "Missing audio for " + event);
            }
        }
        SurvivalProbe.log("SOUNDS horn events=2 resolved samples=64");
        for (var entry : DinoRegistry.ENTRIES) {
            var mob = entry.type().get().create(mc.level);
            String id = entry.species().id();
            verifyModel(mc, mob, id, id + "/" + id + "_male");
            mob.hatch();
            verifyTexture(mc, mob, id + "/" + id + "_juvenile");
        }
        for (var type : List.of(TimeTravel.ALPHA, TimeTravel.TYRANT)) {
            var boss = type.get().create(mc.level);
            String path = "bosses/" + type.getId().getPath();
            verifyModel(mc, boss, path, path);
            var tag = boss.saveWithoutId(new CompoundTag());
            tag.putBoolean("EraEnraged", true);
            boss.load(tag);
            verifyTexture(mc, boss, path + "_enraged");
        }
        var sovereign = EndgameBossGear.SCULK_SOVEREIGN.get().create(mc.level);
        String path = "bosses/boss_sculk_sovereign";
        verifyModel(mc, sovereign, path, path);
        var data = sovereign.saveWithoutId(new CompoundTag());
        data.putInt("CoreExposedTicks", 60);
        sovereign.load(data);
        verifyTexture(mc, sovereign, path + "_exposed");

        for (String armor : List.of("dino_hide", "mammoth_fur", "scarab", "abyssal_scale")) {
            for (String slot : List.of("helmet", "chestplate", "leggings", "boots")) {
                var extension = IClientItemExtensions.of(Expansion.item(armor + "_" + slot));
                check(extension.getClass().getEnclosingClass() == com.dinoworldteam.dinoworld.client.DinoArmorClient.class,
                        "Missing armor extension for " + armor + " " + slot);
            }
        }
        for (String name : List.of("scarab_greatsword", "abyssal_echo_greatsword")) {
            var model = mc.getModelManager().getModel(ModelResourceLocation.inventory(DinoWorld.id(name)));
            check(model.getClass().getSimpleName().equals("Blade"), "Missing bloom model for " + name);
        }
        SurvivalProbe.log("RENDER species=" + DinoRegistry.ENTRIES.size()
                + " adult+juvenile bosses=3 normal+alternate armor=16 bloom=2");
    }

    private static void verifyModel(Minecraft mc, Entity entity, String id, String texture) {
        var renderer = mc.getEntityRenderDispatcher().getRenderer(entity);
        check(renderer instanceof GeoEntityRenderer<?>, "Missing GeckoLib renderer for " + id);
        var geo = ((GeoEntityRenderer<?>) renderer).getGeoModel();
        check(geo.getBakedModel(DinoWorld.id("geo/" + id + ".geo.json")) != null, "Missing geometry " + id);
        check(mc.getResourceManager().getResource(DinoWorld.id("animations/" + id + ".animation.json")).isPresent(),
                "Missing animation " + id);
        verifyTexture(mc, entity, texture);
    }

    private static void verifyTexture(Minecraft mc, Entity entity, String texture) {
        var actual = mc.getEntityRenderDispatcher().getRenderer(entity).getTextureLocation(entity);
        check(actual.equals(DinoWorld.id("textures/entity/" + texture + ".png"))
                && mc.getResourceManager().getResource(actual).isPresent(), "Unexpected texture for " + texture + ": " + actual);
    }
}
