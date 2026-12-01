# Komentojen tuloste (rtk)

Bash-komennot ajetaan [rtk:n](https://github.com/rtk-ai/rtk) kautta, ja niiden tuloste on
tiivistetty: olennainen tieto säilyy, toisteinen kohina jätetään pois. Pidä tiivistettyä tulostetta
täydellisenä tuloksena: aja komennot normaalisti ja yhdistä toisiinsa liittyvät komennot samaan
kutsuun. Jos tulos on lyhennetty, tuloste kertoo itse, miten koko tulos saadaan. Aja komento
muodossa `rtk bypass <komento>` vain, jos tulos on käyttökelvoton: tyhjä, vaikka tulostetta selvästi
odotettiin, ristiriidassa paluukoodin kanssa tai sotkuinen.

Read-, Grep- ja Glob-työkaluja rtk ei tiivistä. Asennus ja hookit: `.claude/hooks/`.
