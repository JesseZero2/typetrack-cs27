const keyboard = document.getElementById('keyboard-model');

if (keyboard) {
    const styleKeyboard = () => {
        const materials = keyboard.model?.materials ?? [];

        materials.forEach((material) => {
            const name = material.name.toLowerCase();
            const pbr = material.pbrMetallicRoughness;

            // Crimson accent keys
            if (name.includes('accent') || name.includes('escape') || name.includes('esc')) {
                pbr.setBaseColorFactor('#ff4655');
                pbr.setMetallicFactor(0.15);
                pbr.setRoughnessFactor(0.45);
            }

            // Dark keyboard body
            else if (name.includes('body') || name.includes('case') || name.includes('frame')) {
                pbr.setBaseColorFactor('#151922');
                pbr.setMetallicFactor(0.5);
                pbr.setRoughnessFactor(0.35);
            }

            // Jake's keycap texture uses a white multiplier; do not tint it away.
            else if (name === 'keycaps') {
                pbr.setBaseColorFactor('#ffffff');
                pbr.setMetallicFactor(0.0);
                pbr.setRoughnessFactor(0.7);
            }
            // Other dark mechanical parts retain the existing presentation.
            else {
                pbr.setBaseColorFactor('#292c36');
                pbr.setMetallicFactor(0.1);
                pbr.setRoughnessFactor(0.65);
            }
        });

        console.table(
            materials.map((material) => ({
                name: material.name,
            })),
        );
    };
    keyboard.addEventListener('load', styleKeyboard);
    if(keyboard.loaded)styleKeyboard();
}
