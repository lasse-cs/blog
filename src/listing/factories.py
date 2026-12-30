from wagtail_factories import PageFactory

from listing.models import ListingItemPage, ListingPage


class ListingPageFactory(PageFactory):
    class Meta:
        model = ListingPage


class ListingItemPageFactory(PageFactory):
    description = "<p>Listing item description.</p>"

    class Meta:
        model = ListingItemPage
