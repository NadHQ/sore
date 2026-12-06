from django import forms


class AddToCartForm(forms.Form):
    quantity = forms.IntegerField(
        label="Количество",
        min_value=1,
        max_value=999,
        initial=1,
        widget=forms.NumberInput(attrs={"min": 1, "max": 999}),
    )


class UpdateCartItemForm(forms.Form):
    quantity = forms.IntegerField(
        label="Количество",
        min_value=0,
        max_value=999,
        widget=forms.NumberInput(attrs={"min": 0, "max": 999}),
    )
