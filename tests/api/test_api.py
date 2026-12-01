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

    def test_read_index_returns_html(client):
        """Test that GET / returns the frontend HTML page."""
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "Recipe UI" in response.text

    def test_get_recipes_db_empty_and_filtered(client, sample_recipe_payload):
        """Test GET /recipes-db when empty, populated, and filtered by name."""
        empty_resp = client.get("/recipes-db")
        assert empty_resp.status_code == 200
        assert "No recipes found" in empty_resp.text

        client.post("/recipes", json=sample_recipe_payload)

        second_payload = {
            "name": "Garlic Roasted Potatoes",
            "recipe_ingredients": [
                {
                    "ingredient": {
                        "name": "Baby Potatoes",
                        "dietary_tags": ["GLUTEN_FREE"],
                    },
                    "quantity": 1.0,
                    "unit": "lb",
                }
            ],
            "instructions": [
                {
                    "description": "Roast at 425F until golden.",
                    "equipment": ["baking sheet"],
                    "prep_time": 25,
                    "include_in_prep_time": True,
                }
            ],
        }
        client.post("/recipes", json=second_payload)

        all_resp = client.get("/recipes-db")
        assert all_resp.status_code == 200
        assert "Gluten-Free Pancakes" in all_resp.text
        assert "Garlic Roasted Potatoes" in all_resp.text

        filtered_resp = client.get("/recipes-db", params={"name": "Pancakes"})
        assert filtered_resp.status_code == 200
        assert "Gluten-Free Pancakes" in filtered_resp.text
        assert "Garlic Roasted Potatoes" not in filtered_resp.text


def test_update_recipe_success_and_not_found(client, sample_recipe_payload):
    """Test updating an existing recipe via PUT /recipes/{id} and 404 on missing ID."""
    created = client.post("/recipes", json=sample_recipe_payload).json()
    recipe_id = created["id"]

    updated_payload = {
        "name": "Lemon Almond Pancakes",
        "recipe_ingredients": [
            {
                "ingredient": {"name": "Almond Flour", "dietary_tags": ["GLUTEN_FREE"]},
                "quantity": 2.0,
                "unit": "cups",
            },
            {
                "ingredient": {
                    "name": "Lemon Zest",
                    "dietary_tags": ["GLUTEN_FREE", "NUT_FREE"],
                },
                "quantity": 1.0,
                "unit": "tbsp",
            },
        ],
        "instructions": [
            {
                "description": "Fold in lemon zest and cook on griddle.",
                "equipment": ["griddle"],
                "prep_time": 15,
                "include_in_prep_time": True,
            }
        ],
    }

    update_resp = client.put(f"/recipes/{recipe_id}", json=updated_payload)
    assert update_resp.status_code == 200
    assert "updated successfully" in update_resp.json()["message"]

    list_resp = client.get("/recipes-db")
    assert "Lemon Almond Pancakes" in list_resp.text
    assert "Gluten-Free Pancakes" not in list_resp.text

    missing_resp = client.put("/recipes/999999", json=updated_payload)
    assert missing_resp.status_code == 404


def test_delete_recipe_success_and_not_found(client, sample_recipe_payload, test_db):
    """Test deleting a recipe via DELETE /recipes/{id} removes it and its children."""
    created = client.post("/recipes", json=sample_recipe_payload).json()
    recipe_id = created["id"]

    delete_resp = client.delete(f"/recipes/{recipe_id}")
    assert delete_resp.status_code == 200
    assert "deleted successfully" in delete_resp.json()["message"]

    assert (
        test_db.query(RecipeModel).filter(RecipeModel.id == recipe_id).first() is None
    )
    assert test_db.query(RecipeIngredientModel).count() == 0
    assert test_db.query(InstructionModel).count() == 0

    second_delete = client.delete(f"/recipes/{recipe_id}")
    assert second_delete.status_code == 404
