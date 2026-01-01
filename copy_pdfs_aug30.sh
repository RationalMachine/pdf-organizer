#!/bin/bash
# Script to copy PDFs added since Aug 30, 2025 to Goodnotes folder

CALIBRE_LIB="/Users/aditya/Documents/Calibre"
DEST="/Users/aditya/Downloads/Copy to Goodnotes"

# Array of file paths (relative to Calibre library)
files=(
"Francois Furet/The Passing of an Illusion (3040)/The Passing of an Illusion - Francois Furet.pdf"
"The Provinces of the Roman Empire From Caesar to Diocletian (Theodore Mommsen) (Z-Library)/Unknown - The Provinces of the Roman Empire From Caesar to Diocletian (Theodore Mommsen) (Z-Lib (3037)/Unknown - The Provinces of the Roman Empir - The Provinces of the Roman Empire From Cae.pdf"
"Martin, Janet/Medieval Russia (3035)/Medieval Russia - Martin, Janet.pdf"
"Duffield, Mark F_/Into the Beehive - The Somali Habr Gidr Clan as an Adaptive Enemy (3033)/Into the Beehive - The Somali Habr Gidr Cl - Duffield, Mark F_.pdf"
"William J. Bernstein/The Delusions of Crowds (3032)/The Delusions of Crowds - William J. Bernstein.pdf"
"Tom Cooper/War in Ukraine_ Volume 6_ The Air War February-March 2022 (3028)/War in Ukraine_ Volume 6_ The Air War Febr - Tom Cooper.pdf"
"War in Ukraine. Volume 2 Russian Invasion, February 2022 (Tom Cooper, Adrien Fontanellaz etc.)/Unknown - War in Ukraine. Volume 2 Russian Invasion, February 2022 (Tom Cooper, Adrien Fontanel (3027)/Unknown - War in Ukraine. Volume 2 Russian - War in Ukraine. Volume 2 Russian Invasion,.pdf"
"How Russia Fights/How Russia Fights_ A Compendium of Troika Observations on Russia's Special Military Operations (3026)/How Russia Fights_ A Compendium of Troika - How Russia Fights.pdf"
"Seaver, Kirsten A., 1934-/The frozen echo _ Greenland and the exploration of North America, ca. A.D. 1000-1500 (3016)/The frozen echo _ Greenland and the explor - Seaver, Kirsten A., 1934-.pdf"
"Europe, India/Unknown - Europe, India, and the Limits of Secularism (Jakob De Roover) (Z-Library) (3011)/Unknown - Europe, India, and the Limits of - Europe, India.pdf"
"The Politics of Islam The Muslim Brothers/Unknown - The Politics of Islam The Muslim Brothers and the State in the Arab Gulf (Birol Baska (3010)/Unknown - The Politics of Islam The Muslim - The Politics of Islam The Muslim Brothers.pdf"
"Kothari, Rajni/Caste in Indian politics (3001)/Caste in Indian politics - Kothari, Rajni.pdf"
"The Organization of Ukrainian Nationalists/The Organization of Ukrainian Nationalists and Its Attitude toward Germans and Jews_ Iaroslav S (2974)/The Organization of Ukrainian Nationalists - The Organization of Ukrainian Nationalists.pdf"
"Hildinger, Erik/Warriors of the Steppe _ a military history of Central Asia, 500 B.C. to 1700 A.D_ (2973)/Warriors of the Steppe _ a military histor - Hildinger, Erik.pdf"
"Unknown/Eisenhower, Dulles, and Dienbienphu_ _The Day We Didn't Go to War_ Revisited (2972)/Eisenhower, Dulles, and Dienbienphu_ _The - Unknown.pdf"
"Manvir Singh/Shamanism_ The Timeless Religion (2968)/Shamanism_ The Timeless Religion - Manvir Singh.pdf"
"Unknown/OSINT Techniques Resources for Uncovering Online -- Michael Bazzell -- 10, 2023 -- Michael Bazz (2952)/OSINT Techniques Resources for Uncovering - Unknown.pdf"
"Michael Bazzell/OSINT Techniques 11th Edition (2951)/OSINT Techniques 11th Edition - Michael Bazzell.pdf"
"Masse, Mark/REST API design rulebook (2950)/REST API design rulebook - Masse, Mark.pdf"
"Mike Amundsen/Restful Web API Patterns and Practices Cookbook (2949)/Restful Web API Patterns and Practices Coo - Mike Amundsen.pdf"
"Katrina Clokie/A Practical Guide to Testing in DevOps (2948)/A Practical Guide to Testing in DevOps - Katrina Clokie.pdf"
"Beizer, Boris, 1934-/Software testing techniques (2947)/Software testing techniques - Beizer, Boris, 1934-.pdf"
"ISTQB certification -- Dorothy Graham, Erik van Veenendaal, Isabel Evans, Rex Black -- 1 editio/Microsoft Word - ISTQB -Foundations of Software Testing.doc (2946)/Microsoft Word - ISTQB -Foundations of Sof - ISTQB certification -- Dorothy Graham, Eri.pdf"
"Jorgensen, Paul/Software testing _ a craftsman's approach (2945)/Software testing _ a craftsman's approach - Jorgensen, Paul.pdf"
"Lisa Crispin/Agile Testing_ A Practical Guide for Testers and Agile Teams (2944)/Agile Testing_ A Practical Guide for Teste - Lisa Crispin.pdf"
"3rd Edition -- Glenford J Myers -- 036a9d7b6d7c1d48f92f193ef06f8177 -- Anna's Archive/The Art of Software Testing (2943)/The Art of Software Testing - 3rd Edition -- Glenford J Myers -- 036a9d7.pdf"
"Michael Bazzell/OSINT Techniques_ Resources for Uncovering Online Information (2942)/OSINT Techniques_ Resources for Uncovering - Michael Bazzell.pdf"
"Unknown/Fifteen Axioms for Intelligence Analysts (2939)/Fifteen Axioms for Intelligence Analysts - Unknown.pdf"
"libgen.li/Don MacLeod - How to Find Out Anything From Extreme Google Searches to Scouring Government Docu (2938)/Don MacLeod - How to Find Out Anything Fro - libgen.li.pdf"
"Rae Baker/Deep Dive (2937)/Deep Dive - Rae Baker.pdf"
"Unknown/Microsoft Word - OperatorHandbook_v1_3.docx (2936)/Microsoft Word - OperatorHandbook_v1_3.doc - Unknown.pdf"
"Unknown/The Japanese Empire Grand Strategy from the Meiji Restoration to the Pacific War (S.C.M. Paine) (2933)/The Japanese Empire Grand Strategy from th - Unknown.pdf"
"Michael R.J. Bonner/In Defense of Civilization (2928)/In Defense of Civilization - Michael R.J. Bonner.pdf"
"Touraj Daryaee/The Limits of Sasanian History_ Between Iranian, Islamic, and Late Antique Studies (2923)/The Limits of Sasanian History_ Between Ir - Touraj Daryaee.pdf"
"Aditya Bhuyan/Shooting an Elephant _ The Orwell Foundation (2922)/Shooting an Elephant _ The Orwell Foundati - Aditya Bhuyan.pdf"
"Aditya Bhuyan/Chinua Achebe, _An Image of Africa_ Racism in Conrad's Heart of Darkness_ (2921)/Chinua Achebe, _An Image of Africa_ Racism - Aditya Bhuyan.pdf"
"Adam Alrowaiti/Same Revolution, Different Outcome_ Why Did the Syrian Regime Survive the Arab Spring_ (2920)/Same Revolution, Different Outcome_ Why Di - Adam Alrowaiti.pdf"
"Pourshariati, Parvaneh_/Decline and Fall of the Sasanian Empire (2919)/Decline and Fall of the Sasanian Empire - Pourshariati, Parvaneh_.pdf"
"Touraj Daryaee/Sasanian Persia_ The Rise and Fall of an Empire (2918)/Sasanian Persia_ The Rise and Fall of an E - Touraj Daryaee.pdf"
"Administrator/Kaegi_Heraclius-Emperor-of-Byzantium.djvu (2917)/Kaegi_Heraclius-Emperor-of-Byzantium.djvu - Administrator.pdf"
"Unknown/AHBOnlineReviews2022.08.WhatelyOnHowardJoh (2916)/AHBOnlineReviews2022.08.WhatelyOnHowardJoh - Unknown.pdf"
"James Howard-Johnston/Witnesses to a World Crisis_ Historians and Histories of the Middle East in the Seventh Century (2915)/Witnesses to a World Crisis_ Historians an - James Howard-Johnston.pdf"
"Jonathan Boff/Winning and Losing on the Western Front_ The British Third Army and the Defeat of Germany in 19 (2914)/Winning and Losing on the Western Front_ T - Jonathan Boff.pdf"
"Ben Shepherd/Terror in the Balkans (2913)/Terror in the Balkans - Ben Shepherd.pdf"
"Lawrence Sondhaus/Strategic Culture and Ways of War (2912)/Strategic Culture and Ways of War - Lawrence Sondhaus.pdf"
"Kakel, Carroll P., III, Dr/The American West and the Nazi East_ A Comparative and Interpretive Perspective (2911)/The American West and the Nazi East_ A Com - Kakel, Carroll P., III, Dr.pdf"
"Colin S. Gray/The Strategy Bridge_ Theory for Practice (2910)/The Strategy Bridge_ Theory for Practice - Colin S. Gray.pdf"
"Dennis Showalter/Instrument of War (2908)/Instrument of War - Dennis Showalter.pdf"
"Frieser, Karl-Heinz/The Blitzkrieg Legend (2907)/The Blitzkrieg Legend - Frieser, Karl-Heinz.pdf"
"David Stahel/Kiev 1941_ Hitler's Battle for Supremacy in the East (2906)/Kiev 1941_ Hitler's Battle for Supremacy i - David Stahel.pdf"
"Stephen R. Platt/Autumn in the Heavenly Kingdom_ China, the West, and the Epic Story of the Taiping Civil War (2905)/Autumn in the Heavenly Kingdom_ China, the - Stephen R. Platt.pdf"
"Tobie Meyer-Fong/What Remains_ Coming to Terms with Civil War in 19th Century China (2904)/What Remains_ Coming to Terms with Civil W - Tobie Meyer-Fong.pdf"
"Dai, Yingcong;/The White Lotus War (2903)/The White Lotus War - Dai, Yingcong;.pdf"
"Zhang Daye (Author)/The World of a Tiny Insect_ A Memoir of the Taiping Rebellion and Its Aftermath (2902)/The World of a Tiny Insect_ A Memoir of th - Zhang Daye (Author).pdf"
"Stephen R. Platt/Imperial Twilight_ The Opium War and the End of China's Last Golden Age (2901)/Imperial Twilight_ The Opium War and the E - Stephen R. Platt.pdf"
"Robert Bickers/The Scramble for China (2900)/The Scramble for China - Robert Bickers.pdf"
"Karl Galinsky/AUGUSTUS_ INTRODUCTION TO THE LIFE OF AN EMPEROR (2899)/AUGUSTUS_ INTRODUCTION TO THE LIFE OF AN E - Karl Galinsky.pdf"
"Edward J. Watts/Mortal Republic (2898)/Mortal Republic - Edward J. Watts.pdf"
"Alston, Richard; Alston, Richard;/Rome's Revolution (2897)/Rome's Revolution - Alston, Richard; Alston, Richard;.pdf"
"Adrian Goldsworthy/Augustus (2896)/Augustus - Adrian Goldsworthy.pdf"
"Battal Dogan/Colonial and Postcolonial Oil Politics in the Persian Gulf (2893)/Colonial and Postcolonial Oil Politics in - Battal Dogan.pdf"
"Edward W. Said/Orientalism (2892)/Orientalism - Edward W. Said.pdf"
"Robert Vitalis/Oilcraft (2891)/Oilcraft - Robert Vitalis.pdf"
"Timothy Mitchell/Carbon Democracy_ Political Power in the Age of Oil (2890)/Carbon Democracy_ Political Power in the A - Timothy Mitchell.pdf"
"Jeff D. Colgan/Petro-Aggression_ When Oil Causes War (2889)/Petro-Aggression_ When Oil Causes War - Jeff D. Colgan.pdf"
"Ross, Michael L_/The Oil Curse (2888)/The Oil Curse - Ross, Michael L_.pdf"
"Paul Staniland/Ordering Violence (2887)/Ordering Violence - Paul Staniland.pdf"
"Jim Krane/Energy Kingdoms (2886)/Energy Kingdoms - Jim Krane.pdf"
)

# Counter for successful copies
count=0
failed=0

echo "Starting to copy PDF files..."
echo ""

for file in "${files[@]}"; do
    src="${CALIBRE_LIB}/${file}"
    if [ -f "$src" ]; then
        cp "$src" "$DEST/"
        if [ $? -eq 0 ]; then
            echo "✓ Copied: $(basename "$file")"
            ((count++))
        else
            echo "✗ Failed to copy: $(basename "$file")"
            ((failed++))
        fi
    else
        echo "✗ File not found: $(basename "$file")"
        ((failed++))
    fi
done

echo ""
echo "================================"
echo "Copy complete!"
echo "Successfully copied: $count files"
echo "Failed: $failed files"
echo "Destination: $DEST"
