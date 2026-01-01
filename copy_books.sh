#!/bin/bash
# Script to copy epub and PDF files to Koreader folder

CALIBRE_LIB="/Users/aditya/Documents/Calibre"
DEST="/Users/aditya/Downloads/Copy to Koreader"

# Array of file paths (relative to Calibre library)
files=(
"Jonathan Crary/Scorched Earth (3045)/Scorched Earth - Jonathan Crary.epub"
"Barbara Demick/Eat the Buddha_ Life and Death in a Tibetan Town (3044)/Eat the Buddha_ Life and Death in a Tibeta - Barbara Demick.epub"
"Sheila Miyoshi Jager/Brothers at War (3043)/Brothers at War - Sheila Miyoshi Jager.epub"
"Barbara Demick/Nothing to Envy_ Ordinary Lives in North Korea (3042)/Nothing to Envy_ Ordinary Lives in North K - Barbara Demick.epub"
"Andrei Lankov/The Real North Korea_ Life and Politics in the Failed Stalinist Utopia (3041)/The Real North Korea_ Life and Politics in - Andrei Lankov.epub"
"Francois Furet/The Passing of an Illusion (3040)/The Passing of an Illusion - Francois Furet.pdf"
"Harris, Jonathan/Byzantium and the Crusades (3039)/Byzantium and the Crusades - Harris, Jonathan.epub"
"Potter, D. S_/The Roman Empire at Bay, AD 180-395 (3038)/The Roman Empire at Bay, AD 180-395 - Potter, D. S_.epub"
"The Provinces of the Roman Empire From Caesar to Diocletian (Theodore Mommsen) (Z-Library)/Unknown - The Provinces of the Roman Empire From Caesar to Diocletian (Theodore Mommsen) (Z-Lib (3037)/Unknown - The Provinces of the Roman Empir - The Provinces of the Roman Empire From Cae.pdf"
"Oxbow Books/Tracing the Indo-Europeans (3036)/Tracing the Indo-Europeans - Oxbow Books.epub"
"Martin, Janet/Medieval Russia (3035)/Medieval Russia - Martin, Janet.pdf"
"Srinath Raghavan/1971 (3034)/1971 - Srinath Raghavan.epub"
"Duffield, Mark F_/Into the Beehive - The Somali Habr Gidr Clan as an Adaptive Enemy (3033)/Into the Beehive - The Somali Habr Gidr Cl - Duffield, Mark F_.pdf"
"William J. Bernstein/The Delusions of Crowds (3032)/The Delusions of Crowds - William J. Bernstein.pdf"
"Earl J. Hess;/War Underground (3029)/War Underground - Earl J. Hess;.epub"
"Tom Cooper/War in Ukraine_ Volume 6_ The Air War February-March 2022 (3028)/War in Ukraine_ Volume 6_ The Air War Febr - Tom Cooper.pdf"
"War in Ukraine. Volume 2 Russian Invasion, February 2022 (Tom Cooper, Adrien Fontanellaz etc.)/Unknown - War in Ukraine. Volume 2 Russian Invasion, February 2022 (Tom Cooper, Adrien Fontanel (3027)/Unknown - War in Ukraine. Volume 2 Russian - War in Ukraine. Volume 2 Russian Invasion,.pdf"
"How Russia Fights/How Russia Fights_ A Compendium of Troika Observations on Russia's Special Military Operations (3026)/How Russia Fights_ A Compendium of Troika - How Russia Fights.pdf"
"Scott G. Bruce/The Penguin Book of Hell (3025)/The Penguin Book of Hell - Scott G. Bruce.epub"
"William J. Bernstein/The Delusions of Crowds (3024)/The Delusions of Crowds - William J. Bernstein.epub"
"Mattias Desmet/The Psychology of Totalitarianism (3023)/The Psychology of Totalitarianism - Mattias Desmet.epub"
"Ann Coulter/Demonic_ How the Liberal Mob Is Endangering America (3022)/Demonic_ How the Liberal Mob Is Endangerin - Ann Coulter.epub"
"Reflections on the Revolution in France/Edmund Burke (3021)/Edmund Burke - Reflections on the Revolution in France.epub"
"Tamim Ansary/Destiny Disrupted (3020)/Destiny Disrupted - Tamim Ansary.epub"
"Philip Short/Mao (3019)/Mao - Philip Short.epub"
"Seaver, Kirsten A., 1934-/The frozen echo _ Greenland and the exploration of North America, ca. A.D. 1000-1500 (3016)/The frozen echo _ Greenland and the explor - Seaver, Kirsten A., 1934-.pdf"
"Gyan Prakash/Emergency Chronicles_ Indira Gandhi and Democracy's Turning Point (3015)/Emergency Chronicles_ Indira Gandhi and De - Gyan Prakash.epub"
"Philip Short/Pol Pot (3014)/Pol Pot - Philip Short.epub"
"Makarand R. Paranjape/The Death and Afterlife of Mahatma Gandhi (3013)/The Death and Afterlife of Mahatma Gandhi - Makarand R. Paranjape.epub"
"de Tocqueville, Alexis/Democracy in America (3012)/Democracy in America - de Tocqueville, Alexis.epub"
"Europe, India/Unknown - Europe, India, and the Limits of Secularism (Jakob De Roover) (Z-Library) (3011)/Unknown - Europe, India, and the Limits of - Europe, India.pdf"
"The Politics of Islam The Muslim Brothers/Unknown - The Politics of Islam The Muslim Brothers and the State in the Arab Gulf (Birol Baska (3010)/Unknown - The Politics of Islam The Muslim - The Politics of Islam The Muslim Brothers.pdf"
"Sita Ram Goel/Genesis And Growth Of Nehruism_ Volume I_ Commitment to Communism (3009)/Genesis And Growth Of Nehruism_ Volume I_ - Sita Ram Goel.epub"
"Hanssen, Jens (EDT); Weiss, Max (EDT)/Arabic Thought Against the Authoritarian Age _ Towards an Intellectual History of the Present ( (3008)/Arabic Thought Against the Authoritarian A - Hanssen, Jens (EDT); Weiss, Max (EDT).epub"
"Theodore Dalrymple/Life at the Bottom_ The Worldview That Makes the Underclass (3007)/Life at the Bottom_ The Worldview That Mak - Theodore Dalrymple.epub"
"Prasannan Parthasarathi/Why Europe Grew Rich and Asia Did Not (3006)/Why Europe Grew Rich and Asia Did Not - Prasannan Parthasarathi.epub"
"Link, Stefan J.;/Forging Global Fordism (3005)/Forging Global Fordism - Link, Stefan J.;.epub"
"Mariana Mazzucato/The Entrepreneurial State (3004)/The Entrepreneurial State - Mariana Mazzucato.epub"
"Ahmed Rashid/Taliban (3003)/Taliban - Ahmed Rashid.epub"
"Neil Irwin/The Alchemists_ Three Central Bankers and a World on Fire (3002)/The Alchemists_ Three Central Bankers and - Neil Irwin.epub"
"Kothari, Rajni/Caste in Indian politics (3001)/Caste in Indian politics - Kothari, Rajni.pdf"
"Tamim Ansary/Destiny Disrupted (2999)/Destiny Disrupted - Tamim Ansary.epub"
"Thomas Sowell/A Conflict of Visions_ Idealogical Origins of Political Struggles (2998)/A Conflict of Visions_ Idealogical Origins - Thomas Sowell.epub"
"Theodore Dalrymple/Life at the Bottom_ The Worldview That Makes the Underclass (2996)/Life at the Bottom_ The Worldview That Mak - Theodore Dalrymple.epub"
"Ruixue Jia/The Highest Exam (2995)/The Highest Exam - Ruixue Jia.epub"
"Thomas Sowell/A Conflict of Visions_ Idealogical Origins of Political Struggles (2992)/A Conflict of Visions_ Idealogical Origins - Thomas Sowell.epub"
"The Organization of Ukrainian Nationalists/The Organization of Ukrainian Nationalists and Its Attitude toward Germans and Jews_ Iaroslav S (2974)/The Organization of Ukrainian Nationalists - The Organization of Ukrainian Nationalists.pdf"
"Hildinger, Erik/Warriors of the Steppe _ a military history of Central Asia, 500 B.C. to 1700 A.D_ (2973)/Warriors of the Steppe _ a military histor - Hildinger, Erik.pdf"
"Unknown/Eisenhower, Dulles, and Dienbienphu_ _The Day We Didn't Go to War_ Revisited (2972)/Eisenhower, Dulles, and Dienbienphu_ _The - Unknown.pdf"
"Manvir Singh/Shamanism_ The Timeless Religion (2968)/Shamanism_ The Timeless Religion - Manvir Singh.epub"
"Manvir Singh/Shamanism_ The Timeless Religion (2968)/Shamanism_ The Timeless Religion - Manvir Singh.pdf"
"Bevins, Vincent/The Jakarta Method_ Washington's Anticommunist Crusade and the Mass Murder Program that Shaped (2966)/The Jakarta Method_ Washington's Anticommu - Bevins, Vincent.epub"
"Joel Adam Struthers/Appel (2963)/Appel - Joel Adam Struthers.epub"
"Kylene Beers/Reading Nonfiction (2961)/Reading Nonfiction - Kylene Beers.epub"
"Alexander Mikaberidze/The Burning of Moscow (2959)/The Burning of Moscow - Alexander Mikaberidze.epub"
"Alexander Mikaberidze/The Battle of the Berezina (2958)/The Battle of the Berezina - Alexander Mikaberidze.epub"
)

# Counter for successful copies
count=0
failed=0

echo "Starting to copy files..."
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
