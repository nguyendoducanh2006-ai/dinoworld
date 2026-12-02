package com.dinoworldteam.dinoworld.gameplay;
import net.minecraft.world.item.*;
import net.minecraft.tags.TagKey;
import net.minecraft.core.registries.Registries;
import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.data.Species;
import java.util.List;
public final class FoodRules{
    public static String kind(ItemStack stack){
        for(String k:List.of("carnivore","herbivore","fish","insect"))
            if(stack.is(Expansion.item(k+"_ration"))||stack.is(TagKey.create(Registries.ITEM,DinoWorld.id("foods/"+k))))return k;
        return "";
    }
    public static int nutrition(Species species,ItemStack stack){
        String kind=kind(stack);
        boolean insect=species.group().equals("ArthropodLandAI")||species.id().equals("meganeura");
        boolean accepts=kind.equals(switch(species.diet()){case "herbivore"->"herbivore";case "piscivore"->"fish";default->"carnivore";}) || insect && kind.equals("insect");
        return accepts?(stack.is(Expansion.item(kind+"_ration"))?45:15):0;
    }
}
