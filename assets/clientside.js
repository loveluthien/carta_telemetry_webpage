window.dash_clientside = Object.assign({}, window.dash_clientside, {
    telemetry: {
        detectOsTheme: function () {
            var prefersDark =
                window.matchMedia &&
                window.matchMedia("(prefers-color-scheme: dark)").matches;
            return !prefersDark;
        },
        switchStylesheet: function (isLight) {
            var targetFile = isLight ? "cosmo.min.css" : "cyborg.min.css";
            var links = document.querySelectorAll('link[rel="stylesheet"]');
            for (var i = 0; i < links.length; i++) {
                var href = links[i].getAttribute("href");
                if (href && href.indexOf("_themes/") !== -1) {
                    var nextHref = href.replace(
                        /(_themes\/)(?:cosmo|cyborg)\.min\.css/,
                        "$1" + targetFile
                    );
                    if (nextHref !== href) {
                        links[i].setAttribute("href", nextHref);
                    }
                    break;
                }
            }
            return window.dash_clientside.no_update;
        },
    },
});
