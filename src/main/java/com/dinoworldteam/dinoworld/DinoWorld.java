package com.dinoworldteam.dinoworld;

import com.dinoworldteam.dinoworld.datagen.SpeciesData;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.dinoworldteam.dinoworld.registry.DinosaurSounds;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;

@Mod(DinoWorld.ID)
public final class DinoWorld {
    public static final String ID = "dinoworld";

    public DinoWorld(IEventBus bus, net.neoforged.fml.ModContainer container) {
        DinoRegistry.register(bus);
        com.dinoworldteam.dinoworld.gameplay.Expansion.register(bus);
        com.dinoworldteam.dinoworld.gameplay.ExplorationSites.register(bus);
        com.dinoworldteam.dinoworld.gameplay.PaleontologistVillager.register(bus);
        com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.register(bus);
        com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.register(bus);
        com.dinoworldteam.dinoworld.gameplay.EndgameBossGear.register(bus);
        DinosaurSounds.register(bus);
        com.dinoworldteam.dinoworld.gameplay.DinoConfig.register(container);
        net.neoforged.neoforge.common.NeoForge.EVENT_BUS.addListener(com.dinoworldteam.dinoworld.entity.EraEcology::tick);
        bus.addListener(SpeciesData::gather);
        bus.addListener(com.dinoworldteam.dinoworld.gameplay.GunNetwork::register);
        bus.addListener(DinoWorld::registerCapabilities);
        com.dinoworldteam.dinoworld.gameplay.GunNetwork.registerGameplayHooks();
        net.neoforged.neoforge.common.NeoForge.EVENT_BUS.addListener(com.dinoworldteam.dinoworld.splicer.DnaSplicer::registerRecipes);
        net.neoforged.neoforge.common.NeoForge.EVENT_BUS.addListener(DinoWorld::venom);
    }

    private static void registerCapabilities(net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent event) {
        event.registerBlockEntity(
                net.neoforged.neoforge.capabilities.Capabilities.ItemHandler.BLOCK,
                com.dinoworldteam.dinoworld.gameplay.Expansion.STORAGE.get(),
                (be, side) -> side == null
                        ? new net.neoforged.neoforge.items.wrapper.InvWrapper(be)
                        : new net.neoforged.neoforge.items.wrapper.SidedInvWrapper(be, side)
        );
    }

    private static void venom(net.neoforged.neoforge.event.entity.ProjectileImpactEvent event) {
        if(!event.getProjectile().level().isClientSide && event.getRayTraceResult() instanceof net.minecraft.world.phys.EntityHitResult impact) {
            if (impact.getEntity() instanceof com.dinoworldteam.dinoworld.entity.Dinosaur d) {
                var tags=event.getProjectile().getTags();
                if(tags.contains("dw_dart")||tags.contains("dw_apex_dart"))com.dinoworldteam.dinoworld.gameplay.Care.dart(d,tags.contains("dw_apex_dart"));
            } else if (impact.getEntity() instanceof com.dinoworldteam.dinoworld.gameplay.SculkSovereignBoss boss
                    && event.getProjectile().getTags().contains("dw_apex_dart")) {
                boss.exposeCore(100);
            }
        }
        if(event.getProjectile().getTags().contains("dinoworld_venom") && !event.getProjectile().level().isClientSide
                && event.getRayTraceResult() instanceof net.minecraft.world.phys.EntityHitResult hit
                && hit.getEntity() instanceof net.minecraft.world.entity.LivingEntity victim)
            victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.POISON,100));
    }

    public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(ID, path);
    }
}
