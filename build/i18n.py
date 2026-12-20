# -*- coding: utf-8 -*-
"""Interface strings and code-list labels, Serbian (Latin) and English."""

LANGS = ("sr", "en")

# Page slugs per language. Serbian lives at the site root, English under /en/.
PAGES = {
    "home":         {"sr": "",              "en": "en/"},
    "records":      {"sr": "zapisi/",       "en": "en/records/"},
    "record":       {"sr": "zapis/",        "en": "en/record/"},
    "fundraisers":  {"sr": "primaoci/",     "en": "en/recipients/"},
    "fundraiser":   {"sr": "primalac/",     "en": "en/recipient/"},
    "donors":       {"sr": "donatori/",     "en": "en/donors/"},
    "reports":      {"sr": "izvestaji/",    "en": "en/reports/"},
    "methodology":  {"sr": "metodologija/", "en": "en/methodology/"},
    "changes":      {"sr": "promene/",      "en": "en/changes/"},
    "contact":      {"sr": "kontakt/",      "en": "en/contact/"},
}

T = {
    "site_name": {"sr": "Ko je dao Bariču", "en": "Who gave to Barič"},
    "tagline": {
        "sr": "Javni pregled donacija i pomoći za Barič posle eksplozija u fabrici Prva iskra, 12. decembra 2026.",
        "en": "A public record of donations and aid for Barič after the explosions at the Prva Iskra factory on 12 December 2026.",
    },
    "nav_home": {"sr": "Ukupno", "en": "Totals"},
    "nav_records": {"sr": "Donacije", "en": "Donations"},
    "nav_fundraisers": {"sr": "Primaoci", "en": "Recipients"},
    "nav_reports": {"sr": "Izveštaji", "en": "Reports"},
    "nav_methodology": {"sr": "Metodologija", "en": "Methodology"},
    "nav_changes": {"sr": "Promene", "en": "Change Log"},
    "nav_contact": {"sr": "Kontakt", "en": "Contact"},
    "lang_switch": {"sr": "English", "en": "Srpski"},
    "currency": {"sr": "Valuta", "en": "Currency"},
    "updated": {"sr": "Ažurirano", "en": "Updated"},
    "site_desc": {"sr": "Zapis javno dostupnih podataka o donacijama i pomoći za Barič, nastao uz pomoć veštačke inteligencije i doprinos građana",
                  "en": "An AI-assisted and crowd-sourced record of publicly available data regarding donations and aid for Barič"},
    "data_updated": {"sr": "Podaci ažurirani", "en": "Data last updated"},
    "min_note_a": {"sr": "Svi podaci o davanju na ovom sajtu predstavljaju pouzdani minimum onoga što je dato. Stvarno davanje je mnogo veće. Ispravke, dopune ili nove prijave davanja pošaljite ",
                   "en": "All giving data on this site represents a reliable minimum of what has been given. Real giving is much larger. Please submit corrections, updates or new reports of giving "},
    "min_note_link": {"sr": "ovde", "en": "here"},
    "total_head": {"sr": "Ukupno dato Bariču do danas", "en": "Total Given to Date for Barič"},
    "box_private": {"sr": "Iz privatnih izvora", "en": "From Private Sources"},
    "box_government": {"sr": "Iz državnih izvora", "en": "From Governments"},
    "box_combined": {"sr": "Ukupna davanja", "en": "Total Giving"},
    "gift_records": {"sr": "zapisa o donacijama", "en": "donation records"},
    "no_value_count": {"sr": "zapisa o donacijama trenutno nema objavljenu vrednost.", "en": "donation records currently have no published value."},
    "replay": {"sr": "Ponovi animaciju", "en": "Replay"},
    "key_numbers": {"sr": "Ključni brojevi", "en": "Key Numbers"},
    "kn_share_given": {"sr": "obećane vrednosti zabeleženo je i kao dato", "en": "of the value pledged has also been recorded as given"},
    "kn_gov_given": {"sr": "najavljene državne pomoći je dato do sada", "en": "of announced government aid has been given so far"},
    "kn_records": {"sr": "zapisa o donacijama od {d} donatora", "en": "donation records from {d} donors"},
    "kn_countries": {"sr": "zemalja iz kojih dolaze donatori", "en": "countries donors have given from"},
    "kn_novalue": {"sr": "donacija bez objavljene vrednosti ({p}% svih)", "en": "donations with no published value ({p}% of all)"},
    "kn_sources": {"sr": "navoda iz izvora, iz {o} medija i drugih izvora", "en": "source citations from {o} outlets and other sources"},
    "news_head": {"sr": "Najnovije vesti o davanju za Barič", "en": "Latest News on Giving to Barič"},
    "donations_one": {"sr": "donacija", "en": "donation"},
    "donations_few": {"sr": "donacije", "en": "donations"},
    "donations_many": {"sr": "donacija", "en": "donations"},
    "kn_records2": {"sr": "zapisa o donacijama u bazi", "en": "donation records tracked"},
    "kn_sms": {"sr": "poslatih SMS donacija (sve zemlje, najmanje)", "en": "SMS donations sent (all countries, at least)"},
    "kn_events": {"sr": "praćenih humanitarnih događaja", "en": "fundraising events tracked"},
    "kn_sms_est": {"sr": "od toga {n} procenjeno iz iznosa", "en": "of which {n} estimated from amounts"},
    "kn_online": {"sr": "praćenih onlajn kampanja", "en": "online campaigns tracked"},
    "news_gift": {"sr": "zapis", "en": "record"},

    "fx_note": {
        "sr": "Iznosi preračunati po srednjem kursu Narodne banke Srbije na dan donacije.",
        "en": "Amounts converted at the National Bank of Serbia middle rate on the date of each donation.",
    },
    "fx_approx": {
        "sr": "Za neke datume kurs NBS još nije preuzet, pa je korišćen približan kurs.",
        "en": "NBS rates were not yet available for some dates, so an approximate rate was used.",
    },
    "minimum_note": {
        "sr": "Ovo je pouzdani minimum: beležimo samo donacije o kojima postoji javni izvor. Stvarna pomoć je veća.",
        "en": "This is a reliable minimum: we record only donations with a public source. Real giving is larger.",
    },
    # totals
    "private": {"sr": "Privatni izvori", "en": "Private sources"},
    "government": {"sr": "Državni izvori", "en": "Governments"},
    "combined": {"sr": "Ukupno", "en": "Combined"},
    "given": {"sr": "Dato", "en": "Given"},
    "pledged": {"sr": "Obećano", "en": "Pledged"},
    "given_long": {"sr": "Dato (postoji dokaz da je novac uplaćen ili roba predata primaocu)", "en": "Given (evidence the money was paid or the goods handed to the recipient)"},
    "pledged_long": {"sr": "Obećano (javno najavljeno, još bez dokaza o uplati)", "en": "Pledged (announced, no evidence of payment yet)"},
    "announced": {"sr": "Ukupno najavljeno", "en": "Total announced"},
    "n_gifts": {"sr": "zapisa o donacijama", "en": "donation records"},
    "n_donors": {"sr": "donatora", "en": "donors"},
    "n_unvalued": {"sr": "donacija bez objavljene vrednosti", "en": "donations with no published value"},
    "n_sources": {"sr": "izvora", "en": "sources"},
    "gifts": {"sr": "Donacije", "en": "Donations"},
    "records_count": {"sr": "Br. zapisa", "en": "# of Records"},
    "value": {"sr": "Vrednost", "en": "Value"},
    "share_given": {"sr": "Udeo datog", "en": "Share given"},
    "latest": {"sr": "Najnovije donacije", "en": "Latest donations"},
    "all_records": {"sr": "Sve donacije", "en": "All donations"},
    "agg_note": {
        "sr": "Neki zapisi su zbirni iznosi (npr. ukupno prikupljeno na računu Crvenog krsta). Donacije koje su već posebno zabeležene oduzimaju se od zbirnog iznosa, da se ništa ne bi računalo dvaput.",
        "en": "Some records are running totals (for example everything collected on a Red Cross account). Donations already recorded on their own are subtracted from those totals, so nothing is counted twice.",
    },
    # records
    "search": {"sr": "Pretraga", "en": "Search"},
    "search_ph": {"sr": "Donator, primalac, opis…", "en": "Donor, recipient, description…"},
    "all": {"sr": "Sve", "en": "All"},
    "record_no": {"sr": "Br.", "en": "No."},
    "donor": {"sr": "Donator", "en": "Donor"},
    "donor_type": {"sr": "Vrsta donatora", "en": "Donor type"},
    "donor_country": {"sr": "Zemlja donatora", "en": "Donor country"},
    "sector": {"sr": "Sektor donatora", "en": "Donor sector"},
    "recipient": {"sr": "Primalac", "en": "Recipient"},
    "recipient_type": {"sr": "Vrsta primaoca", "en": "Recipient type"},
    "final_benef": {"sr": "Krajnji korisnici", "en": "Final beneficiaries"},
    "amount": {"sr": "Iznos", "en": "Amount"},
    "amount_orig": {"sr": "Iznos u originalnoj valuti", "en": "Amount in original currency"},
    "status": {"sr": "Status", "en": "Status"},
    "purpose": {"sr": "Namena", "en": "Purpose"},
    "support_stage": {"sr": "Faza pomoći", "en": "Support stage"},
    "donation_type": {"sr": "Vrsta donacije", "en": "Donation type"},
    "in_kind": {"sr": "Opis donacije u naturi", "en": "In-kind description"},
    "instance": {"sr": "Vrsta akcije", "en": "Kind of action"},
    "use": {"sr": "Upotreba", "en": "Use"},
    "verification": {"sr": "Provera", "en": "Verification"},
    "confidence": {"sr": "Pouzdanost", "en": "Confidence"},
    "date": {"sr": "Datum", "en": "Date"},
    "description": {"sr": "Opis", "en": "Description"},
    "sources": {"sr": "Izvori", "en": "Sources"},
    "archive": {"sr": "arhiva", "en": "archive"},
    "archive_search": {"sr": "potraži u arhivi", "en": "find in archive"},
    "estimated": {"sr": "procena", "en": "estimate"},
    "est_long": {"sr": "Vrednost je procena.", "en": "The value is an estimate."},
    "valuation": {"sr": "Osnov procene", "en": "Basis of the estimate"},
    "units": {"sr": "Količine", "en": "Quantities"},
    "related": {"sr": "Povezani zapisi", "en": "Related records"},
    "no_value": {"sr": "nema podataka", "en": "no data"},
    "no_value_long": {"sr": "Vrednost nije objavljena u javnim izvorima", "en": "The value has not been published in public sources"},
    "col_name": {"sr": "Naziv", "en": "Name"},
    "sort_hint": {"sr": "Sortiraj", "en": "Sort"},
    "col_filter": {"sr": "Pretraži kolonu", "en": "Search this column"},
    "col_filter_ph": {"sr": "Upišite reč ili frazu", "en": "Type a word or phrase"},
    "col_filter_clear": {"sr": "Obriši", "en": "Clear"},
    "aggregate_badge": {"sr": "zbirni iznos", "en": "running total"},
    "aggregate_rec": {
        "sr": "Ovo je zbirni iznos koji je prikupio posrednik. U ukupnim iznosima računa se samo deo koji nije već zabeležen kao posebna donacija:",
        "en": "This is a running total collected by an intermediary. Totals count only the part not already recorded as separate donations:",
    },
    "counted": {"sr": "Računa se u ukupnom iznosu", "en": "Counted in totals"},
    "shown": {"sr": "Prikazano", "en": "Showing"},
    "of": {"sr": "od", "en": "of"},
    "download": {"sr": "Preuzmi podatke", "en": "Download the data"},
    "family": {"sr": "Porodica", "en": "Family"},
    "family_pending": {"sr": "Porodica (kod se dodeljuje)", "en": "Family (code being assigned)"},
    "family_note": {
        "sr": "Pojedinačne porodice ne imenujemo. Svaka ima stalni kod, da bi se videlo koliko je pomoći stiglo istoj porodici.",
        "en": "We do not name individual families. Each has a fixed code, so you can see how much help reached the same family.",
    },
    "back_records": {"sr": "Nazad na sve donacije", "en": "Back to all donations"},
    "rate_used": {"sr": "Kurs", "en": "Rate"},
    # fundraisers
    "fund_intro": {
        "sr": "Organizacije, platforme i računi preko kojih se prikuplja novac za Barič. Za svaku kampanju prikazujemo šta je javno obećano i šta je potvrđeno kao dato. Ne objavljujemo brojeve računa privatnih lica.",
        "en": "Organizations, platforms and accounts collecting money for Barič. For each one we show what has been publicly pledged and what is confirmed as given. We do not publish private individuals' accounts.",
    },
    "fund_owner_type": {"sr": "Vrsta organizatora", "en": "Organizer type"},
    "channel": {"sr": "Način uplate", "en": "Channel"},
    "country": {"sr": "Zemlja", "en": "Country"},
    "where_seen": {"sr": "Gde je objavljeno", "en": "Where it was announced"},
    "no_gifts_yet": {"sr": "Još nema objavljenih zapisa za ovaj račun.", "en": "No published records for this account yet."},
    "others_title": {"sr": "Ostala aktivna prikupljanja bez objavljenih zapisa", "en": "Other active fundraisers with no published records yet"},
    "gifts_through": {"sr": "Zabeležene donacije", "en": "Recorded donations"},
    # reports
    "rep_intro": {
        "sr": "Ukupni iznosi po fazi pomoći, nameni, vrsti donacije i krajnjim korisnicima.",
        "en": "Totals by support stage, purpose, donation type and final beneficiaries.",
    },
    "top_amount": {"sr": "Najveći donatori po vrednosti", "en": "Top donors by value"},
    "top_count": {"sr": "Najveći donatori po broju donacija", "en": "Top donors by number of donations"},
    "by_donor_type": {"sr": "Po vrsti donatora", "en": "By donor type"},
    "by_purpose": {"sr": "Po nameni", "en": "By purpose"},
    "by_recipient_type": {"sr": "Po vrsti primaoca", "en": "By recipient type"},
    "by_final": {"sr": "Po krajnjim korisnicima", "en": "By final beneficiaries"},
    "by_donation_type": {"sr": "Po vrsti donacije", "en": "By donation type"},
    "by_country": {"sr": "Po zemlji donatora", "en": "By donor country"},
    "by_stage": {"sr": "Po fazi pomoći", "en": "By support stage"},
    "by_sector": {"sr": "Po sektoru donatora", "en": "By donor sector"},
    "rep_scope": {"sr": "Obuhvat", "en": "Scope"},
    "table_view": {"sr": "Tabela", "en": "Table"},
    "count_short": {"sr": "br.", "en": "no."},
    # changes
    "ch_intro": {
        "sr": "Svaki dan beležimo šta je dodato ili izmenjeno na sajtu.",
        "en": "Every day we log what was added or changed on the site.",
    },
    "ch_added": {"sr": "Dodato", "en": "Added"},
    "ch_updated": {"sr": "Izmenjeno", "en": "Updated"},
    "ch_removed": {"sr": "Uklonjeno", "en": "Removed"},
    "ch_launch": {"sr": "Pokretanje sajta", "en": "Site launched"},
    "ch_fields": {"sr": "promenjeno", "en": "changed"},
    # contact
    "contact_title": {"sr": "Kontakt", "en": "Contact"},
    "contact_intro": {
        "sr": "Ovaj sajt postoji da bi pomoć bila vidljiva, a ne da bi se iko prozivao. Ako primetite grešku, želite da prijavite donaciju ili tražite da se nešto ukloni, pišite nam.",
        "en": "This site exists to make help visible, not to call anyone out. If you spot a mistake, want to report a donation, or want something removed, write to us.",
    },
    "submit_title": {"sr": "Prijavite donaciju", "en": "Report a donation"},
    "submit_text": {
        "sr": "Pošaljite link ka javnom izvoru (vest, objava, sajt donatora ili primaoca), ko je dao, kome, koliko i kada. Objavljujemo samo ono što ima javni izvor.",
        "en": "Send a link to a public source (news story, post, donor or recipient website), who gave, to whom, how much and when. We publish only what has a public source.",
    },
    "removal_title": {"sr": "Ispravka ili uklanjanje", "en": "Correction or removal"},
    "removal_text": {
        "sr": "Navedite broj zapisa (npr. KDB-0012) i šta treba ispraviti ili ukloniti. Na sve zahteve za izmenu ili uklanjanje podataka odgovaramo u roku od 48 sati.",
        "en": "Give the record number (for example KDB-0012) and what should be corrected or removed. We will respond to all requests to change or remove data within 48 hours.",
    },
    "write_us": {"sr": "Pišite nam", "en": "Write to us"},
    "subj_submit": {"sr": "Prijava donacije", "en": "Donation report"},
    "subj_removal": {"sr": "Ispravka ili uklanjanje", "en": "Correction or removal"},
    "report_this": {"sr": "Prijavite grešku u ovom zapisu", "en": "Report a mistake in this record"},
    "footer": {
        "sr": "Nezavisan projekat praćenja davanja. Podaci su slobodni za korišćenje uz navođenje izvora.",
        "en": "An independent giving tracker. The data is free to use with attribution.",
    },
}

# Code-list labels (English codes as stored in the database -> Serbian).
CODES_SR = {
    # sector
    "Private philanthropy": "Privatni izvori",
    "Government assistance": "Državni izvori",
    # gift stage
    "Pledged": "Obećano", "Given": "Dato", "Spent": "Potrošeno", "Delivered": "Isporučeno",
    # support stage
    "Immediate": "Neposredna pomoć", "Mid-term": "Srednjoročna pomoć", "Long-term": "Dugoročna pomoć",
    "Mixed": "Mešovito", "Unknown": "Nepoznato", "Other": "Ostalo",
    # donor types
    "Corporate": "Velika kompanija", "SME": "Malo ili srednje preduzeće", "Company": "Kompanija",
    "Corporate Foundation": "Korporativna fondacija", "Private Foundation": "Privatna fondacija",
    "Institutional Foundation": "Institucionalna fondacija", "CSO / Association": "Udruženje / OCD",
    "Foundation or NGO": "Fondacija ili nevladina organizacija",
    "Individual": "Pojedinac", "Mass Individual": "Građani (masovne donacije)",
    "Corporate group": "Grupa kompanija", "Political Party": "Politička stranka", "Religious Entity": "Verska zajednica",
    "Religious Organization": "Verska organizacija",
    "Government - Serbia, national": "Država Srbija",
    "Government - Serbia, provincial or regional": "Pokrajina ili region u Srbiji",
    "Government - Serbia, city or municipality": "Grad ili opština u Srbiji",
    "Government - foreign, national": "Strana država",
    "Government - foreign, regional or municipal": "Strani region, grad ili opština",
    "Government - Local": "Lokalna vlast",
    "International organization": "Međunarodna organizacija",
    # recipient types
    "Individual or Family": "Pojedinac ili porodica",
    "Domestic Association / CSO": "Domaće udruženje / OCD", "Foreign Association / CSO": "Strano udruženje / OCD",
    "Diaspora Association / CSO": "Udruženje dijaspore", "Local / National Government": "Lokalna ili državna vlast",
    "Government": "Državni organ", "Nonprofit": "Neprofitna organizacija",
    "Institution - Education": "Obrazovna ustanova", "Institution - Sport": "Sportska ustanova",
    "Institution - Health": "Zdravstvena ustanova",
    # final beneficiaries
    "People - From Specific Geography": "Stanovnici pogođenog područja",
    "Children/Youth – From Specific Geography": "Deca i mladi sa pogođenog područja",
    "Children/Youth – Without Parental Care": "Deca bez roditeljskog staranja",
    "Children and Youth": "Deca i mladi", "Women and Children": "Žene i deca", "Animals": "Životinje",
    "People - General Population": "Stanovništvo uopšte", "People - In Economic Need": "Socijalno ugroženi",
    # donation types
    "Cash": "Novac", "In Kind - Goods or Materials": "U naturi: roba ili materijal",
    "In Kind - Professional Services": "U naturi: stručne usluge", "In Kind": "U naturi",
    "Mixed - Cash and In Kind": "Novac i natura", "Volunteer": "Volonterski rad",
    # instance
    "Direct donation": "Direktna donacija", "Donation": "Donacija",
    "Call for donations / fundraising campaign": "Poziv na donacije / akcija prikupljanja",
    "Event - concert / production": "Događaj: koncert / predstava", "Benefit event": "Humanitarni događaj",
    # use
    "Humanitarian Support": "Humanitarna pomoć", "Capital Investments": "Kapitalna ulaganja",
    "Supplies / Consumables": "Zalihe i potrošni materijal", "Animal Care": "Briga o životinjama",
    "Services - Social": "Socijalne usluge", "Scholarships": "Stipendije",
    # verification / confidence
    "Source Verified": "Potvrđeno kod izvora", "Media Reported": "Prema medijima",
    "Social Media": "Društvene mreže", "Estimated Values": "Procenjena vrednost",
    "High": "Visoka", "Medium": "Srednja", "Low": "Niska",
    # purposes (from the Barič codebook)
    "Food / Drink": "Hrana / piće", "Clothing": "Odeća", "Bedding": "Posteljina",
    "Personal Care": "Lična higijena i nega", "Furniture": "Nameštaj", "Household Goods": "Predmeti za domaćinstvo",
    "Housing": "Stanovanje", "Transport": "Prevoz", "Cleanup": "Čišćenje",
    "UXO Mitigation": "Uklanjanje neeksplodiranih ubojnih sredstava", "Monitoring": "Praćenje",
    "Health": "Zdravlje", "Mental Health": "Mentalno zdravlje", "Security": "Bezbednost",
    "Construction": "Izgradnja", "Landscaping": "Uređenje zelenih površina", "Public Spaces": "Javni prostori",
    "Economic Livelihoods": "Prihodi i egzistencija", "Education": "Obrazovanje", "Agriculture": "Poljoprivreda",
    "Culture / Heritage": "Kultura / nasleđe", "Sports": "Sport", "Recognition / Awards": "Priznanja / nagrade",
    "Unrestricted": "Bez ograničenja namene",
    # countries
    "Serbia": "Srbija", "Montenegro": "Crna Gora", "Bosnia and Herzegovina": "Bosna i Hercegovina",
    "North Macedonia": "Severna Makedonija", "United States": "SAD", "Slovenia": "Slovenija",
    "Switzerland": "Švajcarska", "Germany": "Nemačka", "Kosovo": "Kosovo", "Sweden": "Švedska",
    "Croatia": "Hrvatska", "Azerbaijan": "Azerbejdžan", "European Union": "Evropska unija",
    "Norway": "Norveška", "United Kingdom": "Velika Britanija", "China": "Kina", "Turkey": "Turska",
    "Austria": "Austrija", "France": "Francuska", "Italy": "Italija", "Hungary": "Mađarska",
    "Russia": "Rusija", "Japan": "Japan", "Greece": "Grčka", "Romania": "Rumunija", "Bulgaria": "Bugarska",
    "Canada": "Kanada", "Australia": "Australija", "Netherlands": "Holandija",
    "Serbia / diaspora": "Srbija / dijaspora", "Serbia / international": "Srbija / međunarodno",
    "Platform / channel": "Platforma / kanal",
}

# Variant spellings in the data -> one code.
NORMALIZE = {
    "Food/Drink": "Food / Drink",
    "In-kind": "In Kind",
    "Mixed": "Mixed",
}

# Common recipient phrases -> Serbian, used when a record has no recipientNameSr.
RECIPIENT_SR = {
    "Barič residents": "Stanovnici Bariča",
    "People affected in Barič": "Pogođeni stanovnici Bariča",
    "Families affected in Barič": "Pogođene porodice u Bariču",
    "Families from Barič": "Porodice iz Bariča",
    "Red Cross of Serbia": "Crveni krst Srbije",
    "Victims in Barič": "Postradali u Bariču",
    "Red Cross of Serbia – Barič account": "Crveni krst Srbije – račun za Barič",
    "Barič residents (channel not stated)": "Stanovnici Bariča (način uplate nije naveden)",
    "Families of the victims in Barič": "Porodice postradalih u Bariču",
    "Children from Barič": "Deca iz Bariča",
    "Government of Serbia – Barič solidarity account (Treasury)": "Vlada Srbije – račun solidarnosti za Barič (Uprava za trezor)",
    "Government of Serbia – Barič solidarity account": "Vlada Srbije – račun solidarnosti za Barič",
    "Barič households": "Domaćinstva u Bariču",
    "Animals in Barič": "Životinje u Bariču",
    "30 most vulnerable families in Barič": "30 najugroženijih porodica u Bariču",
    "Displaced families from Barič": "Raseljene porodice iz Bariča",
    "Most vulnerable families in Barič": "Najugroženije porodice u Bariču",
    "Family of a firefighter who died in Barič": "Porodica vatrogasca poginulog u Bariču",
    "Owners of damaged houses in Barič": "Vlasnici oštećenih kuća u Bariču",
    "Victims of the Barič explosion": "Žrtve eksplozije u Bariču",
    "Families left homeless": "Porodice koje su ostale bez doma",
    "Children in Barič who lost a parent": "Deca iz Bariča koja su izgubila roditelja",
    "100 households in Barič": "100 domaćinstava u Bariču",
    "10 families with children from Barič": "10 porodica sa decom iz Bariča",
    "Children of two fallen first responders": "Deca dvojice poginulih pripadnika hitnih službi",
    "Barič residents, focus on families with children": "Stanovnici Bariča, posebno porodice sa decom",
    "Families affected in Barič (direct cash)": "Pogođene porodice u Bariču (novčana pomoć)",
    "50 children from Barič": "50 dece iz Bariča",
    "Barič residents and affected families (channel not stated)": "Stanovnici Bariča i pogođene porodice (način uplate nije naveden)",
    "Barič household (family code to be assigned)": "Domaćinstvo u Bariču",
    "Households in Barička reka (Barič)": "Domaćinstva u Baričkoj reci (Barič)",
    "Barič donation account (account not specified)": "Račun za Barič (račun nije naveden)",
    "Displaced families (via Red Cross, Obrenovac)": "Raseljene porodice (preko Crvenog krsta Obrenovac)",
    "Barič and nearby places": "Barič i okolna mesta",
    "Collection point, Obrenovac": "Sabirni punkt, Obrenovac",
    "Humanitarian shipments for Barič": "Humanitarne pošiljke za Barič",
    "Barič residents (via the Ministry of Public Investments account)": "Stanovnici Bariča (preko računa Ministarstva za javna ulaganja)",
}

DONOR_PATTERNS_SR = [
    ("Municipality of ", "Opština "),
    ("City of ", "Grad "),
    ("Government of ", "Vlada: "),
    ("Embassy of ", "Ambasada: "),
    ("Donors to the ", "Donatori: "),
    ("Donors to ", "Donatori: "),
    ("Donors via ", "Donatori preko: "),
    ("Citizens of ", "Građani: "),
    ("Employees of ", "Zaposleni: "),
    ("Residents of ", "Meštani: "),
    ("(Montenegro)", "(Crna Gora)"),
    ("(North Macedonia)", "(Severna Makedonija)"),
    ("Autonomous Province of Vojvodina", "AP Vojvodina"),
    ("Red Cross of Serbia", "Crveni krst Srbije"),
    ("Red Cross of Montenegro", "Crveni krst Crne Gore"),
    ("European Union", "Evropska unija"),
    ("Chamber of Commerce of Serbia", "Privredna komora Srbije"),
    ("Unknown transporter", "Nepoznati prevoznik"),
]


def t(key, lang):
    return T[key][lang]


CODES_EN = {"Government assistance": "Governments", "Private philanthropy": "Private sources"}


def code(value, lang):
    if value is None or value == "":
        return "" if lang == "en" else ""
    value = NORMALIZE.get(value, value)
    if lang == "sr":
        return CODES_SR.get(value, value)
    return CODES_EN.get(value, value)

T["records_intro"] = {"sr": "Koristite filtere, sortiranje i pretragu po kolonama ispod da biste dalje istražili pojedinačne zapise o donacijama.",
                      "en": "Use the below filters, column sorts, and column searches to further explore individual records of donation."}
T["records_ask"] = {"sr": "Potreban nam je vaš doprinos! Prijavite potrebne dopune ili ispravke tako što ćete kliknuti na broj donacije, a zatim na dugme Predloži izmenu.",
                    "en": "Your input is needed! Please report needed updates or corrections by clicking on the donation number and then using the Suggest Change button."}
T["suggest_change"] = {"sr": "Predloži izmenu", "en": "Suggest Change"}
T["subj_suggest"] = {"sr": "Predlog izmene", "en": "Suggested change"}

T["nav_donors"] = {"sr": "Donatori", "en": "Donors"}
T["donors_intro"] = {"sr": "Istražite liste najvećih donatora ispod: po vrednosti, po broju donacija, po sektoru donatora, po vrsti donatora i po zemlji donatora.",
                     "en": "Explore the below top lists of donors by value, by # of donations, by donor sector, by donor type, and by donor country."}
T["rep_intro"] = {"sr": "Ukupni iznosi po fazi pomoći, nameni, vrsti donacije i krajnjim korisnicima. Valutu birate gore desno.",
                  "en": "Totals by support stage, purpose, donation type and final beneficiaries. Choose the currency at the top right."}

T.update({
    "recip_intro": {"sr": "Istražite najveće primaoce, kampanje i posrednike koji učestvuju u prikupljanju pomoći i njenom dopremanju do Bariča.",
                    "en": "Explore the top recipients, campaigns and intermediaries involved in raising and getting support to Barič."},
    "campaigns_head": {"sr": "Kampanje", "en": "Campaigns"},
    "family_anon": {"sr": "Pojedinačne pogođene porodice za koje su pokrenute posebne kampanje su anonimizovane i označene jedinstvenim dodeljenim brojem porodice.",
                    "en": "Individual affected families for whom specific campaigns have been created have been anonymized and referred to by a unique assigned family number."},
    "col_campaign": {"sr": "Kampanja / račun", "en": "Campaign / account"},
    "col_ctype": {"sr": "Vrsta kampanje", "en": "Campaign type"},
    "col_udonors": {"sr": "Br. različitih donatora", "en": "# of unique donors"},
    "ct_crowdfunding": {"sr": "Platforma za grupno finansiranje", "en": "Crowdfunding platform"},
    "ct_online": {"sr": "Onlajn", "en": "Online"},
    "ct_bank": {"sr": "Bankovni račun", "en": "Bank account"},
    "ct_sms": {"sr": "SMS linija", "en": "SMS line"},
    "ct_inperson": {"sr": "Prikupljanje uživo", "en": "In-person collection"},
    "ct_mixed": {"sr": "Više kanala", "en": "Mixed channels"},
    "ct_appeal": {"sr": "Poziv na donacije", "en": "Appeal for donations"},
    "events_head": {"sr": "Humanitarni događaji", "en": "Fundraising events"},
    "events_intro": {"sr": "Koncerti, aukcije, bazari, sportski i drugi događaji na kojima je prikupljana pomoć za Barič.",
                     "en": "Concerts, auctions, bazaars, sports and other events where support for Barič was raised."},
    "col_event": {"sr": "Događaj", "en": "Event"},
    "col_etype": {"sr": "Vrsta događaja", "en": "Event type"},
    "accounts_head": {"sr": "Računi i posrednici", "en": "Collection accounts and intermediaries"},
    "see_more": {"sr": "Prikaži sve", "en": "See more"},
    "see_less": {"sr": "Prikaži manje", "en": "See less"},
    "hist_head": {"sr": "Stanje na računu po danima", "en": "Account balance by day"},
    "hist_intro": {"sr": "Stanje prikupljenih sredstava koje primalac objavljuje (poslednje očitavanje u danu). Na početnoj strani grafikon rasta prati ova stanja. Izvor:", "en": "Funds collected, as published by the recipient (last reading of each day). The growth charts on the home page follow these balances. Source:"},
    "hist_balance": {"sr": "Stanje", "en": "Balance"},
    "stdef_Immediate": {"sr": "prvih 30 dana posle 12. 12. 2026.", "en": "first 30 days after 12 Dec 2026"},
    "stdef_Mid-term": {"sr": "od 30 do 90 dana posle 12. 12. 2026.", "en": "30 to 90 days after 12 Dec 2026"},
    "stdef_Long-term": {"sr": "više od 90 dana posle 12. 12. 2026.", "en": "more than 90 days after 12 Dec 2026"},
})

T.update({
    "col_pct": {"sr": "% ukupno najavljenog", "en": "% of total announced"},
    "industry": {"sr": "Delatnost (kompanije)", "en": "Industry (companies)"},
})

T["col_channels"] = {"sr": "Kanali davanja", "en": "Channels"}
