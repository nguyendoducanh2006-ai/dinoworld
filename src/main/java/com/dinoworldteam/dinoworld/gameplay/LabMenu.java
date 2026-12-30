package com.dinoworldteam.dinoworld.gameplay;

import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

public final class LabMenu extends AbstractContainerMenu {
    public final LabStorage storage;
    public final String machine;
    private final BlockPos pos;
    private final ContainerData data;
    private final int machineSlots;

    public LabMenu(int id, Inventory inv, RegistryFriendlyByteBuf buf) {
        this(
                id,
                inv,
                resolveStorage(inv, buf.readBlockPos()),
                buf.readUtf(64),
                new SimpleContainerData(6));
    }

    private static LabStorage resolveStorage(Inventory inv, BlockPos pos) {
        if (inv.player.level().getBlockEntity(pos) instanceof LabStorage lab) return lab;
        return new LabStorage(pos, inv.player.level().getBlockState(pos));
    }

    public LabMenu(int id, Inventory inv, LabStorage storage, String machine, ContainerData data) {
        super(Expansion.LAB_MENU.get(), id);
        this.storage = storage;
        this.pos = storage.getBlockPos();
        this.machine = machine;
        this.data = data;

        switch (machine) {
            case "dna_analyzer" -> {
                addSlot(filteredSlot(storage, 0, 36, 26,
                        s -> LabStorage.isColdSample(s) || LabStorage.isWarmSample(s) || LabStorage.isNaturalDna(s), 64));
                addSlot(filteredSlot(storage, 1, 36, 52, s -> s.is(Items.EGG), 64));
                addSlot(outputSlot(storage, 2, 124, 39));
            }
            case "archaeology_analyzer" -> {
                addSlot(filteredSlot(storage, 0, 40, 39,
                        s -> s.is(Expansion.item("ancient_inscribed_stone"))
                                || s.is(Expansion.item("prehistoric_plant_fossil")),
                        64));
                addSlot(outputSlot(storage, 1, 114, 39));
                addSlot(outputSlot(storage, 2, 136, 39));
            }
            case "egg_incubator" -> {
                addSlot(filteredSlot(storage, 0, 56, 39,
                        s -> s.getItem() instanceof com.dinoworldteam.dinoworld.registry.IncubationItem, 1));
                addSlot(filteredSlot(storage, 1, 106, 39, LabStorage::isHeater, 64));
            }
            case "hybrid_splicing_chamber" -> {
                addSlot(filteredSlot(storage, 0, 24, 24, LabStorage::isAnyDna, 64));
                addSlot(filteredSlot(storage, 1, 24, 52, LabStorage::isAnyDna, 64));
                addSlot(filteredSlot(storage, 2, 62, 38, s -> s.is(Expansion.item("mutagen_dna")), 64));
                addSlot(outputSlot(storage, 3, 134, 38));
            }
            case "food_synthesizer" -> {
                addSlot(filteredSlot(storage, 0, 36, 26, LabStorage::isRawFood, 64));
                addSlot(filteredSlot(storage, 1, 36, 52, LabStorage::isRawFood, 64));
                addSlot(outputSlot(storage, 2, 124, 39));
            }
            case "feeder" -> {
                for (int i = 0; i < LabStorage.SLOT_COUNT; i++) {
                    int sx = 14 + (i % 3) * 20;
                    int sy = 24 + (i / 3) * 20;
                    addSlot(filteredSlot(storage, i, sx, sy, s -> !FoodRules.kind(s).isEmpty(), 64));
                }
            }
            case "time_machine" -> addSlot(filteredSlot(storage, 0, 26, 36, LabStorage::isPortalKey, 1));
            default -> addSlot(new Slot(storage, 0, 80, 38));
        }

        this.machineSlots = this.slots.size();

        // Standard player inventory (27 slots) + hotbar (9 slots)
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(inv, col + row * 9 + 9, 8 + col * 18, 84 + row * 18));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(inv, col, 8 + col * 18, 142));
        }

        addDataSlots(data);
    }

    private static Slot filteredSlot(Container c, int idx, int x, int y, Predicate<ItemStack> filter, int maxStack) {
        return new Slot(c, idx, x, y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return filter.test(stack);
            }

            @Override
            public int getMaxStackSize() {
                return Math.min(super.getMaxStackSize(), maxStack);
            }

            @Override
            public int getMaxStackSize(ItemStack stack) {
                return Math.min(super.getMaxStackSize(stack), maxStack);
            }
        };
    }

    private static Slot outputSlot(Container c, int idx, int x, int y) {
        return new Slot(c, idx, x, y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return false;
            }
        };
    }

    public int machineSlots() {
        return machineSlots;
    }

    public int progress() {
        return data.get(0);
    }

    public int maxProgress() {
        return data.get(1);
    }

    public int temperature() {
        return data.get(2);
    }

    public int statusCode() {
        return data.get(3);
    }

    public int mutagenStored() {
        return data.get(4);
    }

    public int mutagenCost() {
        return data.get(5);
    }

    @Override
    public boolean clickMenuButton(Player player, int buttonId) {
        if (!stillValid(player)) return false;
        if (buttonId == 0 && machine.equals("time_machine") && player.level() instanceof ServerLevel serverLevel) {
            return storage.ignitePortal(serverLevel);
        }
        return false;
    }

    @Override
    public boolean stillValid(Player player) {
        if (player.level().isClientSide) return player.canInteractWithBlock(pos, 4.5);
        return !storage.isRemoved() && storage.getLevel() == player.level()
                && Container.stillValidBlockEntity(storage, player);
    }

    @Override
    public void clicked(int slot, int button, net.minecraft.world.inventory.ClickType type, Player player) {
        if (!stillValid(player)) return;
        ItemStack before = storage.getItem(0).copy();
        super.clicked(slot, button, type, player);
        storage.recordDeposit(player, before);
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        if (!stillValid(player) || index < 0 || index >= slots.size()) return ItemStack.EMPTY;
        ItemStack before = storage.getItem(0).copy();
        ItemStack copy = ItemStack.EMPTY;
        Slot clicked = this.slots.get(index);
        if (!clicked.hasItem()) return copy;

        ItemStack stack = clicked.getItem();
        copy = stack.copy();

        if (index < machineSlots) {
            if (!this.moveItemStackTo(stack, machineSlots, machineSlots + 36, true)) {
                return ItemStack.EMPTY;
            }
        } else {
            boolean movedToMachine = false;
            for (int i = 0; i < machineSlots; i++) {
                Slot target = this.slots.get(i);
                if (target.mayPlace(stack) && this.moveItemStackTo(stack, i, i + 1, false)) {
                    movedToMachine = true;
                    if (stack.isEmpty()) break;
                }
            }
            if (!movedToMachine) {
                int hotbarStart = machineSlots + 27;
                if (index < hotbarStart) {
                    if (!this.moveItemStackTo(stack, hotbarStart, machineSlots + 36, false)) {
                        return ItemStack.EMPTY;
                    }
                } else if (!this.moveItemStackTo(stack, machineSlots, hotbarStart, false)) {
                    return ItemStack.EMPTY;
                }
            }
        }

        if (stack.isEmpty()) clicked.setByPlayer(ItemStack.EMPTY);
        else clicked.setChanged();

        if (stack.getCount() == copy.getCount()) return ItemStack.EMPTY;
        clicked.onTake(player, stack);
        storage.recordDeposit(player, before);
        return copy;
    }
}
