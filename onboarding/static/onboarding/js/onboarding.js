$(document).ready(function() {
  var showMdHelp = $("#show-md-help");
  var hideMdHelp = $("#hide-md-help");
  var mdHelp = $("#md-help");

  showMdHelp.click(function(event) {
    event.preventDefault();
    showMdHelp.addClass("hidden");
    hideMdHelp.removeClass("hidden");
    mdHelp.removeClass("hidden");
  });

  hideMdHelp.click(function(event) {
    event.preventDefault();
    showMdHelp.removeClass("hidden");
    hideMdHelp.addClass("hidden");
    mdHelp.addClass("hidden");
  });
});
