package com.dinoworldteam.dinoworld.client;

import net.minecraft.client.Minecraft;

public final class GuidebookClient {
    public static void open() {
        Minecraft.getInstance().setScreen(new GuidebookScreen());
    }
}
