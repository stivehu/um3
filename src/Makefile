translate-create-pro:
	echo -n "SOURCES = " >messages/translate.pro
	find messages/.. -name \*py | sed 's/messages\///' | xargs echo -n >>messages/translate.pro
	echo "" >>messages/translate.pro
	echo -n "FORMS = " >>messages/translate.pro
	find messages/.. -name \*ui | sed 's/messages\///' | xargs echo -n >>messages/translate.pro
	echo "" >>messages/translate.pro
	echo "TRANSLATIONS    = hu_HU.ts" >>messages/translate.pro
	echo "" >>messages/translate.pro

translate-update:
#	lupdate . -ts messages/hu_HU.ts -no-obsolete
#	pyside2-lupdate -verbose messages/translate.pro
	# a pylupdate6 nem olvas .pro fájlt: a könyvtárakban az összes .py és .ui fájlt bejárja
	pylupdate6 controller models views --ts messages/hu_HU.ts
translate-lrelease:
	lrelease messages/hu_HU.ts