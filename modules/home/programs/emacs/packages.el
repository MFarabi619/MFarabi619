;; -*- no-byte-compile: t; -*-
;;; $DOOMDIR/packages.el

;; To install a package with Doom you must declare them here and run 'doom sync'
;; on the command line, then restart Emacs for the changes to take effect -- or
;; use 'M-x doom/reload'.

;; To install SOME-PACKAGE from MELPA, ELPA or emacsmirror:
;; (package! some-package)

;; To install a package directly from a remote git repo, you must specify a
;; `:recipe'. You'll find documentation on what `:recipe' accepts here:
;; https://github.com/radian-software/straight.el#the-recipe-format
;; (package! another-package
;;   :recipe (:host github :repo "username/repo"))

;; If the package you are trying to install does not contain a PACKAGENAME.el
;; file, or is located in a subdirectory of the repo, you'll need to specify
;; `:files' in the `:recipe':
;; (package! this-package
;;   :recipe (:host github :repo "username/repo"
;;            :files ("some-file.el" "src/lisp/*.el")))

;; If you'd like to disable a package included with Doom, you can do so here
;; with the `:disable' property:
;; (package! builtin-package :disable t)

;; You can override the recipe of a built in package without having to specify
;; all the properties for `:recipe'. These will inherit the rest of its recipe
;; from Doom or MELPA/ELPA/Emacsmirror:
;; (package! builtin-package :recipe (:nonrecursive t))
;; (package! builtin-package-2 :recipe (:repo "myfork/package"))

;; Specify a `:branch' to install a package from a particular branch or tag.
;; This is required for some packages whose default branch isn't 'master' (which
;; our package manager can't deal with; see radian-software/straight.el#279)
;; (package! builtin-package :recipe (:branch "develop"))

;; Use `:pin' to specify a particular commit to install.
;; (package! builtin-package :pin "1a2b3c4d5e")

;; Doom's packages are pinned to a specific commit and updated from release to
;; release. The `unpin!' macro allows you to unpin single packages...
;; (unpin! pinned-package)
;; ...or multiple packages
;; (unpin! pinned-package another-pinned-package)
;; ...Or *all* packages (NOT RECOMMENDED; will likely break things)
;; (unpin! t)

;; (package! org-pandoc-import
;;   :recipe (:host github
;;            :repo "tecosaur/org-pandoc-import"
;;            :files ("*.el" "filters" "preprocessors")))

;; (package! org-gcal)
;; (package! consult-gh)

;; FIXME: Doom's :lang graphql pin 17755a24 was orphaned by an upstream history rewrite on Nov 13, 2026; drop once doomemacs/modules bumps it
(package! graphql-doc :pin "2598feed59cff8228b7fdbe15ea06047ee4cc951")

(package! pg)
(package! nov)
(package! sops)
;; (package! gptel :recipe (:nonrecursive t))

(package! eask)
(package! easky)
(package! eask-mode)
(package! eldoc-eask)
(package! company-eask)
(package! flymake-eask)

(package! vui)
(package! verdict)
(package! buttercup)
;; (package! uniline)

(package! dag-draw)
(package! websocket)

(package! ccls)
(package! disaster)
(package! abc-mode)
(package! kdl-mode)
(package! bats-mode)
(package! sqlup-mode)
(package! eldoc-cmake)
(package! kconfig-ref)
(package! kconfig-mode)
(package! colorful-mode)
(package! devicetree-ts-mode)

(package! nix-update)
(package! nixos-options)

(package! shrface)
(package! mu4e-views)
(package! mu4e-column-faces)
(package! mu4e-marker-icons)

(package! osm)
(package! verb)
(package! empv)
(package! circe)
(package! magit-delta)
(package! magit-todos)

(package! devdocs)
(package! devdocs-browser)
(package! compiler-explorer)

(package! multi-vterm)
(package! compile-multi)
(package! fancy-compilation)
(package! compile-multi-embark)
(package! consult-compile-multi)

(package! org-anki)
(package! ob-duckdb)
(package! org-roam-ui)
(package! org-pdftools)
(package! org-nix-shell)
(package! org-web-tools)
(package! org-auto-tangle)
(package! org-super-agenda)
(package! org-tag-beautify)
(package! org-link-beautify)
(package! org-table-highlight)

;; ================
(package! ob-mermaid)
(package! mermaid-mode)

;; ================
(package! hass)
(package! parrot)
(package! wttrin)
(package! pacmacs)
(package! keycast)
(package! leetcode)
(package! exercism)
(package! key-quiz)
(package! nyan-mode)
(package! fireplace)
(package! fretboard)
(package! speed-type)
(package! chordpro-mode)
(package! all-the-icons)
;; (package! catppuccin-theme)

;; (package! pg     :recipe (:host github :repo "emarsden/pg-el")  :pin "67f50311947a54913d91852ebd6880dbe68930bc")
;; (package! pgmacs :recipe (:host github :repo "emarsden/pgmacs") :pin "04df50eb6cb1cc997deae9c5120ba66353601d3a")


(package! kbd-mode       :recipe (:host github :repo "kmonad/kbd-mode")                  :pin "bb21a64e6ed1e9fb7d71319f13fc4ed0d2f05c0b")
;; (package! codemetrics    :recipe (:host github :repo "emacs-vs/codemetrics")             :pin "863a9ac167ecdf20f3730fd9d308d44314fce903")
(package! kitty-graphics :recipe (:host github :repo "cashmeredev/kitty-graphics.el")    :pin "e9f3590da727ae17fa603a53c019b04bd31e46a1")
(package! nand2tetris    :recipe (:host github :repo "MFarabi619/nand2tetris.el" :files ("nand2tetris.el" "nand2tetris-chips.el" "nand2tetris.mjs")) :pin "849a7a73efc765541627018a9e502edc5f629947")

;; (package! llm-tool-collection :recipe (:host github :repo "skissue/llm-tool-collection") :pin "6d2765a16dc10af2e1d1911bcabf6d7f287e0434")
;; FIXME: Cannot open load file: No such file or directory, hydra | https://github.com/l3kn/org-fc/issues/67
;; (package! org-fc         :recipe (:host sourcehut :repo "l3kn/org-fc" :files (:defaults "awk" "demo.org")) :pin "22144b4c0714544e8415585a4eecd1b1b370ce22")
