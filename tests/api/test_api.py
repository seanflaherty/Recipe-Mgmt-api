"""Integration tests for the Recipe Management API endpoints."""

from recipe_mgmt.models import InstructionModel, RecipeIngredientModel, RecipeModel


def test_create_recipe_success(client, sample_recipe_payload, test_db):
    """Test creating a recipe via POST /recipes persists it and child records."""
    response = client.post("/recipes", json=sample_recipe_payload)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Gluten-Free Pancakes"
    assert data["ingredient_count"] == 1
    assert data["instruction_count"] == 1
    assert "id" in data

    saved = test_db.query(RecipeModel).filter(RecipeModel.id == data["id"]).first()
    assert saved is not None
    assert saved.name == "Gluten-Free Pancakes"
    assert len(saved.ingredients) == 1
    assert saved.ingredients[0].ingredient_name == "unbleached all-purpose flour"
    assert len(saved.instructions) == 1
    assert saved.instructions[0].prep_time == 10
