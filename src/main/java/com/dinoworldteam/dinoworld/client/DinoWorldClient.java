package com.dinoworldteam.dinoworld.client;

import net.fabricmc.api.ClientModInitializer;

public final class DinoWorldClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        InventoryIcons.register();
        SovereignBloom.register();
        DinosaurRenderers.register();
        DinoArmorClient.register();
        DinoGunClient.register();
        DinoMenuBackdrop.register();
        HybridTooltips.register();
        LocalSession.register();
    }
}
