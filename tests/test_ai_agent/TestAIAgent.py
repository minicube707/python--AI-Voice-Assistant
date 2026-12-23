import json
import unittest
from unittest.mock import Mock, patch

import ai_agent.tools as tools


class TestAIAgent(unittest.TestCase):

    DISPLAY_RESULTS = False

    # --------------------------------------------------
    # SEARCH TOOL
    # --------------------------------------------------

    @patch("ai_agent.tools.DDGS")
    def test_search_returns_results(self, mock_ddgs):
        mock_ddgs.return_value.text.return_value = [
            {
                "title": "Python",
                "href": "https://python.org",
                "body": "Official Python website",
            }
        ]

        result = tools.search_tool.invoke({"query": "Python official website"})

        assert "Python" in result
        assert "https://python.org" in result
        assert "Official Python website" in result
        mock_ddgs.return_value.text.assert_called_once_with(
            "Python official website",
            max_results=5,
        )


    @patch("ai_agent.tools.DDGS")
    def test_search_returns_empty_message(self, mock_ddgs):
        mock_ddgs.return_value.text.return_value = []

        result = tools.search_tool.invoke({"query": "unknown topic xyz"})

        assert result == "No results found."


    @patch("ai_agent.tools.DDGS")
    def test_search_returns_at_most_five_results(self, mock_ddgs):
        mock_ddgs.return_value.text.return_value = [
            {
                "title": f"Result {i}",
                "href": f"https://example.com/{i}",
                "body": f"Snippet {i}",
            }
            for i in range(5)
        ]

        result = tools.search_tool.invoke({"query": "test"})

        assert result.count("Title:") == 5
        assert mock_ddgs.return_value.text.call_args.kwargs["max_results"] == 5


    # --------------------------------------------------
    # WIKIPEDIA TOOL
    # --------------------------------------------------

    def mock_response(self, data, status_code=200):
        response = Mock()
        response.status_code = status_code
        response.json.return_value = data
        return response


    @patch("ai_agent.tools.requests.get")
    def test_wiki_returns_summary(self, mock_get):
        mock_get.side_effect = [
            self.mock_response({
                "query": {
                    "search": [{"title": "Python (programming language)"}]
                }
            }),
            self.mock_response({
                "query": {
                    "pages": {
                        "23862": {
                            "extract": "Python is a programming language."
                        }
                    }
                }
            }),
        ]

        result = tools.wiki_tool.invoke({"query": "Python"})

        assert "Python (programming language)" in result
        assert "Python is a programming language." in result
        assert mock_get.call_count == 2

        second_params = mock_get.call_args_list[1].kwargs["params"]
        assert second_params["titles"] == "Python (programming language)"


    @patch("ai_agent.tools.requests.get")
    def test_wiki_returns_no_results(self, mock_get):
        mock_get.return_value = self.mock_response({
            "query": {"search": []}
        })

        result = tools.wiki_tool.invoke({"query": "unknown topic xyz"})

        assert result == "No Wikipedia results found."
        assert mock_get.call_count == 1


    @patch("ai_agent.tools.requests.get")
    def test_wiki_handles_search_http_error(self, mock_get):
        mock_get.return_value = self.mock_response({}, 503)

        result = tools.wiki_tool.invoke({"query": "Python"})

        assert "503" in result
        assert mock_get.call_count == 1


    @patch("ai_agent.tools.requests.get")
    def test_wiki_limits_summary_to_1000_characters(self, mock_get):
        mock_get.side_effect = [
            self.mock_response({
                "query": {"search": [{"title": "Example"}]}
            }),
            self.mock_response({
                "query": {
                    "pages": {
                        "1": {"extract": "A" * 1500}
                    }
                }
            }),
        ]

        result = tools.wiki_tool.invoke({"query": "Example"})

        summary = result.split("Summary: ", 1)[1]
        assert len(summary) == 1000


    # --------------------------------------------------
    # WEATHER TOOL
    # --------------------------------------------------

    @patch("ai_agent.tools.requests.get")
    def test_weather_returns_forecast(self, mock_get):
        mock_get.side_effect = [
            self.mock_response({
                "results": [{
                    "latitude": 48.8566,
                    "longitude": 2.3522,
                    "name": "Paris",
                    "country": "France",
                }]
            }),
            self.mock_response({
                "current": {
                    "temperature_2m": 18.0,
                    "apparent_temperature": 17.0,
                    "weather_code": 1,
                    "wind_speed_10m": 12.0,
                },
                "daily": {
                    "temperature_2m_max": [21.0],
                    "temperature_2m_min": [13.0],
                    "precipitation_probability_max": [20],
                },
            }),
        ]

        result = tools.get_weather.invoke({"city": "Paris"})

        assert "Paris, France" in result
        assert "18.0 °C" in result
        assert "17.0 °C" in result
        assert "21.0 °C" in result
        assert "13.0 °C" in result
        assert "20 %" in result
        assert "12.0 km/h" in result
        assert mock_get.call_count == 2

        # Vérifie que la météo est demandée aux coordonnées trouvées.
        weather_params = mock_get.call_args_list[1].kwargs["params"]
        assert weather_params["latitude"] == 48.8566
        assert weather_params["longitude"] == 2.3522


    @patch("ai_agent.tools.requests.get")
    def test_weather_city_not_found(self, mock_get):
        mock_get.return_value = self.mock_response({"results": []})

        result = tools.get_weather.invoke({"city": "VilleInexistanteXYZ"})

        assert "VilleInexistanteXYZ" in result
        assert "pas trouvé" in result
        assert mock_get.call_count == 1


    @patch("ai_agent.tools.requests.get")
    def test_weather_propagates_http_error(self, mock_get):
        mock_get.return_value.raise_for_status.side_effect = (
            tools.requests.HTTPError("API unavailable")
        )

        with self.assertRaises(tools.requests.HTTPError):
            tools.get_weather.invoke({"city": "Paris"})


    # --------------------------------------------------
    # TOOL SCHEMAS
    # --------------------------------------------------

    def test_tool_names_and_arguments(self):
        assert tools.search_tool.name == "search_tool"
        assert tools.wiki_tool.name == "wiki_tool"
        assert tools.get_weather.name == "get_weather"

        assert "query" in tools.search_tool.args
        assert "query" in tools.wiki_tool.args
        assert "city" in tools.get_weather.args